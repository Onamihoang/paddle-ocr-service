"""
Edit service for managing OCR result edits.

This service provides functionality for updating, verifying, and managing
edit history for OCR results.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from collections import defaultdict

from src.models.ocr_result import OCRResult, BoundingBox
from src.models.edit_history import (
    EditHistory,
    EditAction,
)


class EditService:
    """
    Service for managing OCR result edits.

    Provides methods for updating text, bounding boxes, verification status,
    and managing edit history with undo/redo functionality.
    """

    def __init__(self):
        """Initialize the edit service."""
        self._results: Dict[str, OCRResult] = {}
        self._history: Dict[str, List[EditHistory]] = defaultdict(list)
        self._version_counter: Dict[str, int] = defaultdict(int)

    def register_result(self, result: OCRResult) -> None:
        """
        Register an OCR result for tracking.

        Args:
            result: The OCR result to register
        """
        self._results[result.id] = result

    def get_result(self, result_id: str) -> Optional[OCRResult]:
        """
        Get an OCR result by ID.

        Args:
            result_id: The ID of the OCR result

        Returns:
            The OCR result or None if not found
        """
        return self._results.get(result_id)

    def update_text(
        self,
        result_id: str,
        new_text: str,
        user: str,
        notes: Optional[str] = None
    ) -> OCRResult:
        """
        Update the text content of an OCR result.

        Args:
            result_id: ID of the OCR result to update
            new_text: New text content
            user: Username/ID of the user making the change
            notes: Optional notes about the change

        Returns:
            Updated OCR result

        Raises:
            ValueError: If result_id not found or new_text is the same as current
        """
        result = self._results.get(result_id)
        if not result:
            raise ValueError(f"OCR result not found: {result_id}")

        if result.current_text == new_text:
            raise ValueError("New text is the same as current text")

        # Store old value
        old_text = result.current_text

        # Create edit history entry
        version = self._increment_version(result_id)
        history = EditHistory(
            result_id=result_id,
            action=EditAction.TEXT_UPDATE,
            field_name="edited_text",
            old_value=old_text,
            new_value=new_text,
            user_id=user,
            username=user,
            notes=notes,
            version=version,
            metadata={
                "edit_distance": self._calculate_levenshtein_distance(old_text, new_text),
                "character_change": len(new_text) - len(old_text),
            }
        )
        self._history[result_id].append(history)

        # Update the result
        result.edited_text = new_text
        result.edited_by = user
        result.edited_at = datetime.now()

        return result

    def update_bbox(
        self,
        result_id: str,
        new_bbox: BoundingBox,
        user: str,
        notes: Optional[str] = None
    ) -> OCRResult:
        """
        Update the bounding box of an OCR result.

        Args:
            result_id: ID of the OCR result to update
            new_bbox: New bounding box
            user: Username/ID of the user making the change
            notes: Optional notes about the change

        Returns:
            Updated OCR result

        Raises:
            ValueError: If result_id not found
        """
        result = self._results.get(result_id)
        if not result:
            raise ValueError(f"OCR result not found: {result_id}")

        # Store old bbox
        old_bbox = result.bbox

        # Calculate movement distance
        old_center = old_bbox.get_center()
        new_center = new_bbox.get_center()
        movement_distance = old_center.distance_to(new_center)

        # Create edit history entry
        version = self._increment_version(result_id)
        history = EditHistory(
            result_id=result_id,
            action=EditAction.BBOX_UPDATE,
            field_name="bbox",
            old_value=old_bbox.model_dump(),
            new_value=new_bbox.model_dump(),
            user_id=user,
            username=user,
            notes=notes,
            version=version,
            metadata={
                "movement_distance": movement_distance,
                "old_area": old_bbox.get_area(),
                "new_area": new_bbox.get_area(),
            }
        )
        self._history[result_id].append(history)

        # Update the result
        result.bbox = new_bbox
        result.edited_by = user
        result.edited_at = datetime.now()

        return result

    def verify(
        self,
        result_id: str,
        user: str,
        notes: Optional[str] = None
    ) -> OCRResult:
        """
        Mark an OCR result as verified.

        Args:
            result_id: ID of the OCR result to verify
            user: Username/ID of the user verifying
            notes: Optional notes about the verification

        Returns:
            Updated OCR result

        Raises:
            ValueError: If result_id not found
        """
        result = self._results.get(result_id)
        if not result:
            raise ValueError(f"OCR result not found: {result_id}")

        if result.is_verified:
            raise ValueError(f"OCR result {result_id} is already verified")

        # Create edit history entry
        version = self._increment_version(result_id)
        history = EditHistory(
            result_id=result_id,
            action=EditAction.VERIFY,
            field_name="is_verified",
            old_value=False,
            new_value=True,
            user_id=user,
            username=user,
            notes=notes,
            version=version,
        )
        self._history[result_id].append(history)

        # Update the result
        result.is_verified = True
        result.edited_by = user
        result.edited_at = datetime.now()

        return result

    def unverify(
        self,
        result_id: str,
        user: str,
        notes: Optional[str] = None
    ) -> OCRResult:
        """
        Mark an OCR result as unverified.

        Args:
            result_id: ID of the OCR result to unverify
            user: Username/ID of the user unverifying
            notes: Optional notes about the unverification

        Returns:
            Updated OCR result

        Raises:
            ValueError: If result_id not found
        """
        result = self._results.get(result_id)
        if not result:
            raise ValueError(f"OCR result not found: {result_id}")

        if not result.is_verified:
            raise ValueError(f"OCR result {result_id} is already unverified")

        # Create edit history entry
        version = self._increment_version(result_id)
        history = EditHistory(
            result_id=result_id,
            action=EditAction.UNVERIFY,
            field_name="is_verified",
            old_value=True,
            new_value=False,
            user_id=user,
            username=user,
            notes=notes,
            version=version,
        )
        self._history[result_id].append(history)

        # Update the result
        result.is_verified = False
        result.edited_by = user
        result.edited_at = datetime.now()

        return result

    def revert(
        self,
        result_id: str,
        version: int,
        user: str,
        notes: Optional[str] = None
    ) -> OCRResult:
        """
        Revert an OCR result to a previous version.

        Args:
            result_id: ID of the OCR result to revert
            version: Version number to revert to
            user: Username/ID of the user reverting
            notes: Optional notes about the revert

        Returns:
            Reverted OCR result

        Raises:
            ValueError: If result_id not found or version invalid
        """
        result = self._results.get(result_id)
        if not result:
            raise ValueError(f"OCR result not found: {result_id}")

        history_list = self._history.get(result_id, [])
        if not history_list:
            raise ValueError(f"No edit history found for {result_id}")

        if version < 0 or version >= len(history_list):
            raise ValueError(f"Invalid version: {version}")

        # Get the target history entry
        target_history = history_list[version]

        # Create revert history entry
        current_version = self._increment_version(result_id)
        revert_history = EditHistory(
            result_id=result_id,
            action=EditAction.REVERT,
            field_name=target_history.field_name,
            old_value=target_history.new_value,
            new_value=target_history.old_value,
            user_id=user,
            username=user,
            notes=notes or f"Reverted to version {version}",
            version=current_version,
            metadata={"reverted_to_version": version}
        )
        self._history[result_id].append(revert_history)

        # Apply the revert based on field type
        if target_history.field_name == "edited_text":
            result.edited_text = target_history.old_value
        elif target_history.field_name == "bbox":
            result.bbox = BoundingBox(**target_history.old_value)
        elif target_history.field_name == "is_verified":
            result.is_verified = target_history.old_value

        result.edited_by = user
        result.edited_at = datetime.now()

        return result

    def get_history(
        self,
        result_id: str,
        limit: Optional[int] = None,
        action_filter: Optional[EditAction] = None
    ) -> List[EditHistory]:
        """
        Get edit history for an OCR result.

        Args:
            result_id: ID of the OCR result
            limit: Optional limit on number of history entries to return
            action_filter: Optional filter by action type

        Returns:
            List of edit history entries (most recent first)
        """
        history_list = self._history.get(result_id, [])

        # Filter by action if specified
        if action_filter:
            history_list = [h for h in history_list if h.action == action_filter]

        # Sort by timestamp (most recent first)
        history_list = sorted(
            history_list,
            key=lambda h: h.timestamp,
            reverse=True
        )

        # Apply limit if specified
        if limit:
            history_list = history_list[:limit]

        return history_list

    def get_all_history(self, user_filter: Optional[str] = None) -> Dict[str, List[EditHistory]]:
        """
        Get all edit history for all results.

        Args:
            user_filter: Optional filter by user ID

        Returns:
            Dictionary mapping result IDs to their edit history
        """
        if user_filter:
            filtered_history = {}
            for result_id, history_list in self._history.items():
                user_history = [h for h in history_list if h.user_id == user_filter]
                if user_history:
                    filtered_history[result_id] = user_history
            return filtered_history

        return dict(self._history)

    def get_edit_statistics(self, result_id: str) -> Dict[str, Any]:
        """
        Get statistics about edits for an OCR result.

        Args:
            result_id: ID of the OCR result

        Returns:
            Dictionary containing edit statistics
        """
        history_list = self._history.get(result_id, [])

        if not history_list:
            return {
                "total_edits": 0,
                "text_edits": 0,
                "bbox_edits": 0,
                "verifications": 0,
                "reverts": 0,
                "unique_editors": 0,
                "last_edited": None,
            }

        # Count by action type
        action_counts = defaultdict(int)
        for h in history_list:
            action_counts[h.action.value] += 1

        # Get unique editors
        unique_editors = set(h.user_id for h in history_list)

        # Get most recent edit
        most_recent = max(history_list, key=lambda h: h.timestamp)

        return {
            "total_edits": len(history_list),
            "text_edits": action_counts.get(EditAction.TEXT_UPDATE.value, 0),
            "bbox_edits": action_counts.get(EditAction.BBOX_UPDATE.value, 0),
            "verifications": action_counts.get(EditAction.VERIFY.value, 0),
            "reverts": action_counts.get(EditAction.REVERT.value, 0),
            "unique_editors": len(unique_editors),
            "last_edited": most_recent.timestamp,
            "action_breakdown": dict(action_counts),
        }

    def _increment_version(self, result_id: str) -> int:
        """Increment and return the version counter for a result."""
        self._version_counter[result_id] += 1
        return self._version_counter[result_id]

    @staticmethod
    def _calculate_levenshtein_distance(s1: str, s2: str) -> int:
        """
        Calculate Levenshtein distance between two strings.

        Args:
            s1: First string
            s2: Second string

        Returns:
            Levenshtein distance
        """
        if len(s1) < len(s2):
            return EditService._calculate_levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]


__all__ = ["EditService"]
