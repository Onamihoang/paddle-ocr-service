"""
Editor endpoints for OCR result editing and verification.
"""

import logging
import uuid
from datetime import datetime
from typing import Dict, Any, List

from fastapi import APIRouter, HTTPException, status, Query

from ..models import (
    TextBlockUpdate,
    BBoxUpdate,
    VerificationRequest,
    EditResponse,
    VerificationResponse,
    HistoryResponse,
    HistoryEntry,
    ErrorResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory storage for demo purposes
# In production, use a database with proper indexing
RESULTS_STORE: Dict[str, Dict[str, Any]] = {}
HISTORY_STORE: Dict[str, List[Dict[str, Any]]] = {}
VERIFICATION_STORE: Dict[str, Dict[str, Any]] = {}


def get_result(result_id: str) -> Dict[str, Any]:
    """
    Retrieve a result by ID.

    Args:
        result_id: Result identifier

    Returns:
        Result data

    Raises:
        HTTPException: If result not found
    """
    if result_id not in RESULTS_STORE:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESULT_NOT_FOUND", "message": f"Result {result_id} not found"}
        )
    return RESULTS_STORE[result_id]


def add_history_entry(
    result_id: str,
    change_type: str,
    changed_by: str,
    previous_value: Any,
    new_value: Any,
    metadata: Dict[str, Any] = None
) -> str:
    """
    Add a history entry for a result change.

    Args:
        result_id: Result identifier
        change_type: Type of change
        changed_by: User/system identifier
        previous_value: Previous value
        new_value: New value
        metadata: Additional metadata

    Returns:
        History entry ID
    """
    if result_id not in HISTORY_STORE:
        HISTORY_STORE[result_id] = []

    history_id = f"hist_{uuid.uuid4().hex[:12]}"

    entry = {
        "history_id": history_id,
        "timestamp": datetime.utcnow(),
        "change_type": change_type,
        "changed_by": changed_by,
        "previous_value": previous_value,
        "new_value": new_value,
        "metadata": metadata or {}
    }

    HISTORY_STORE[result_id].append(entry)

    return history_id


@router.put(
    "/result/{result_id}/text",
    response_model=EditResponse,
    summary="Update text content",
    description="Update the text content of a recognized text block",
    responses={
        200: {"description": "Text updated successfully"},
        404: {"model": ErrorResponse, "description": "Result not found"},
        400: {"model": ErrorResponse, "description": "Invalid request"}
    }
)
async def update_text(
    result_id: str,
    update: TextBlockUpdate,
    user_id: str = Query(..., description="User identifier")
) -> EditResponse:
    """
    Update the text content of a recognized text block.

    Args:
        result_id: Result identifier
        update: Text update data
        user_id: User making the change

    Returns:
        EditResponse with update details
    """
    try:
        # Get existing result
        result = get_result(result_id)

        # Store previous value
        previous_text = result.get("text", "")

        # Update text
        result["text"] = update.text
        result["updated_at"] = datetime.utcnow()

        # Update confidence if provided
        if update.confidence is not None:
            result["confidence"] = update.confidence

        # Add metadata
        if "edit_metadata" not in result:
            result["edit_metadata"] = {}
        if update.metadata:
            result["edit_metadata"].update(update.metadata)

        # Record in history
        history_id = add_history_entry(
            result_id=result_id,
            change_type="edit_text",
            changed_by=user_id,
            previous_value=previous_text,
            new_value=update.text,
            metadata=update.metadata
        )

        logger.info(f"Text updated for result {result_id} by {user_id}")

        return EditResponse(
            status="success",
            result_id=result_id,
            updated_at=result["updated_at"],
            previous_value=previous_text,
            new_value=update.text,
            history_id=history_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating text for {result_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "UPDATE_ERROR", "message": "Failed to update text"}
        )


@router.put(
    "/result/{result_id}/bbox",
    response_model=EditResponse,
    summary="Update bounding box",
    description="Update the bounding box coordinates of a text block",
    responses={
        200: {"description": "Bounding box updated successfully"},
        404: {"model": ErrorResponse, "description": "Result not found"},
        400: {"model": ErrorResponse, "description": "Invalid coordinates"}
    }
)
async def update_bbox(
    result_id: str,
    update: BBoxUpdate,
    user_id: str = Query(..., description="User identifier")
) -> EditResponse:
    """
    Update the bounding box coordinates of a text block.

    Args:
        result_id: Result identifier
        update: Bounding box update data
        user_id: User making the change

    Returns:
        EditResponse with update details
    """
    try:
        # Get existing result
        result = get_result(result_id)

        # Store previous value
        previous_bbox = result.get("bbox", [])

        # Update bounding box
        result["bbox"] = update.bbox
        result["updated_at"] = datetime.utcnow()

        # Update confidence if provided
        if update.confidence is not None:
            result["confidence"] = update.confidence

        # Record in history
        history_id = add_history_entry(
            result_id=result_id,
            change_type="edit_bbox",
            changed_by=user_id,
            previous_value=previous_bbox,
            new_value=update.bbox,
            metadata={"confidence": update.confidence}
        )

        logger.info(f"BBox updated for result {result_id} by {user_id}")

        return EditResponse(
            status="success",
            result_id=result_id,
            updated_at=result["updated_at"],
            previous_value=previous_bbox,
            new_value=update.bbox,
            history_id=history_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating bbox for {result_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "UPDATE_ERROR", "message": "Failed to update bounding box"}
        )


@router.post(
    "/result/{result_id}/verify",
    response_model=VerificationResponse,
    summary="Verify OCR result",
    description="Mark an OCR result as verified or unverified with optional corrections",
    responses={
        200: {"description": "Result verified successfully"},
        404: {"model": ErrorResponse, "description": "Result not found"},
        400: {"model": ErrorResponse, "description": "Invalid verification data"}
    }
)
async def verify_result(
    result_id: str,
    verification: VerificationRequest
) -> VerificationResponse:
    """
    Verify an OCR result as correct or incorrect.

    Args:
        result_id: Result identifier
        verification: Verification data

    Returns:
        VerificationResponse with verification details
    """
    try:
        # Get existing result
        result = get_result(result_id)

        verification_id = f"verify_{uuid.uuid4().hex[:12]}"
        verified_at = datetime.utcnow()

        # Store verification
        VERIFICATION_STORE[verification_id] = {
            "verification_id": verification_id,
            "result_id": result_id,
            "verified": verification.verified,
            "verified_at": verified_at,
            "verified_by": verification.verifier,
            "corrections": verification.corrections or [],
            "notes": verification.notes
        }

        # Update result
        result["verified"] = verification.verified
        result["verified_at"] = verified_at
        result["verified_by"] = verification.verifier

        # Record in history
        add_history_entry(
            result_id=result_id,
            change_type="verify",
            changed_by=verification.verifier,
            previous_value=result.get("verified", False),
            new_value=verification.verified,
            metadata={
                "corrections": verification.corrections,
                "notes": verification.notes
            }
        )

        logger.info(f"Result {result_id} verified by {verification.verifier}")

        return VerificationResponse(
            status="success",
            result_id=result_id,
            verified=verification.verified,
            verified_at=verified_at,
            verified_by=verification.verifier,
            verification_id=verification_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying result {result_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "VERIFICATION_ERROR", "message": "Failed to verify result"}
        )


@router.get(
    "/result/{result_id}/history",
    response_model=HistoryResponse,
    summary="Get edit history",
    description="Retrieve the complete edit history for an OCR result",
    responses={
        200: {"description": "History retrieved successfully"},
        404: {"model": ErrorResponse, "description": "Result not found"}
    }
)
async def get_result_history(
    result_id: str,
    limit: int = Query(default=50, ge=1, le=500, description="Maximum number of history entries"),
    offset: int = Query(default=0, ge=0, description="Offset for pagination")
) -> HistoryResponse:
    """
    Get the complete edit history for an OCR result.

    Args:
        result_id: Result identifier
        limit: Maximum number of entries to return
        offset: Pagination offset

    Returns:
        HistoryResponse with history entries
    """
    try:
        # Verify result exists
        get_result(result_id)

        # Get history entries
        history_entries = HISTORY_STORE.get(result_id, [])

        # Sort by timestamp (newest first)
        sorted_history = sorted(
            history_entries,
            key=lambda x: x["timestamp"],
            reverse=True
        )

        # Apply pagination
        paginated_history = sorted_history[offset:offset + limit]

        # Convert to HistoryEntry models
        history_models = [
            HistoryEntry(**entry)
            for entry in paginated_history
        ]

        return HistoryResponse(
            status="success",
            result_id=result_id,
            total_changes=len(history_entries),
            history=history_models
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving history for {result_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "HISTORY_ERROR", "message": "Failed to retrieve history"}
        )


@router.get(
    "/result/{result_id}",
    summary="Get result details",
    description="Retrieve detailed information about an OCR result",
    responses={
        200: {"description": "Result retrieved successfully"},
        404: {"model": ErrorResponse, "description": "Result not found"}
    }
)
async def get_result_details(result_id: str) -> Dict[str, Any]:
    """
    Get detailed information about an OCR result.

    Args:
        result_id: Result identifier

    Returns:
        Result data with metadata
    """
    try:
        result = get_result(result_id)

        # Get verification status
        verification = None
        for ver_id, ver_data in VERIFICATION_STORE.items():
            if ver_data["result_id"] == result_id:
                verification = ver_data
                break

        # Get edit count
        edit_count = len(HISTORY_STORE.get(result_id, []))

        return {
            "status": "success",
            "result_id": result_id,
            "result": result,
            "verification": verification,
            "edit_count": edit_count,
            "has_history": edit_count > 0
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving result {result_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "RETRIEVAL_ERROR", "message": "Failed to retrieve result"}
        )


@router.post(
    "/result/{result_id}/rollback/{history_id}",
    response_model=EditResponse,
    summary="Rollback to previous version",
    description="Rollback a result to a previous state using history ID",
    responses={
        200: {"description": "Rollback successful"},
        404: {"model": ErrorResponse, "description": "Result or history entry not found"}
    }
)
async def rollback_result(
    result_id: str,
    history_id: str,
    user_id: str = Query(..., description="User identifier")
) -> EditResponse:
    """
    Rollback a result to a previous state.

    Args:
        result_id: Result identifier
        history_id: History entry ID to rollback to
        user_id: User performing the rollback

    Returns:
        EditResponse with rollback details
    """
    try:
        # Get result
        result = get_result(result_id)

        # Find history entry
        history_entries = HISTORY_STORE.get(result_id, [])
        history_entry = None

        for entry in history_entries:
            if entry["history_id"] == history_id:
                history_entry = entry
                break

        if not history_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "HISTORY_NOT_FOUND", "message": f"History entry {history_id} not found"}
            )

        # Store current value
        current_value = result.get(history_entry["change_type"].replace("edit_", ""))

        # Rollback to previous value
        field_name = history_entry["change_type"].replace("edit_", "")
        previous_value = history_entry["previous_value"]

        result[field_name] = previous_value
        result["updated_at"] = datetime.utcnow()

        # Record rollback in history
        rollback_history_id = add_history_entry(
            result_id=result_id,
            change_type=f"rollback_{field_name}",
            changed_by=user_id,
            previous_value=current_value,
            new_value=previous_value,
            metadata={"rollback_to": history_id}
        )

        logger.info(f"Result {result_id} rolled back to {history_id} by {user_id}")

        return EditResponse(
            status="success",
            result_id=result_id,
            updated_at=result["updated_at"],
            previous_value=current_value,
            new_value=previous_value,
            history_id=rollback_history_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rolling back result {result_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "ROLLBACK_ERROR", "message": "Failed to rollback result"}
        )


# Utility endpoint to create a demo result for testing
@router.post(
    "/result/demo",
    summary="Create demo result",
    description="Create a demo OCR result for testing editor endpoints (development only)",
    include_in_schema=True
)
async def create_demo_result() -> Dict[str, Any]:
    """
    Create a demo OCR result for testing.

    Returns:
        Created result data
    """
    result_id = f"result_{uuid.uuid4().hex[:12]}"

    demo_result = {
        "result_id": result_id,
        "text": "Sample OCR text for editing",
        "confidence": 0.92,
        "bbox": [[100, 100], [400, 100], [400, 130], [100, 130]],
        "block_id": f"blk_{uuid.uuid4().hex[:8]}",
        "language": "en",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "verified": False
    }

    RESULTS_STORE[result_id] = demo_result

    return {
        "status": "success",
        "message": "Demo result created",
        "result_id": result_id,
        "result": demo_result
    }
