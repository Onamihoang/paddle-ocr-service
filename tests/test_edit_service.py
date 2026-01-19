"""Tests for EditService."""

import pytest
from datetime import datetime

from src.services.edit_service import EditService
from src.models.ocr_result import OCRResult, BoundingBox, Point
from src.models.edit_history import EditAction


def make_bbox(x1, y1, x2, y2):
    """Helper to create a BoundingBox from corner coordinates."""
    return BoundingBox(points=[
        Point(x=x1, y=y1),
        Point(x=x2, y=y1),
        Point(x=x2, y=y2),
        Point(x=x1, y=y2),
    ])


@pytest.fixture
def edit_service():
    """Create an EditService instance."""
    return EditService()


@pytest.fixture
def sample_ocr_result():
    """Create a sample OCR result for testing."""
    return OCRResult(
        original_text="Hello World",
        confidence=0.95,
        bbox=make_bbox(10, 20, 100, 50),
    )


class TestEditServiceRegistration:
    """Test EditService registration."""

    def test_register_result(self, edit_service, sample_ocr_result):
        """Test registering an OCR result."""
        edit_service.register_result(sample_ocr_result)

        retrieved = edit_service.get_result(sample_ocr_result.id)
        assert retrieved is not None
        assert retrieved.id == sample_ocr_result.id

    def test_get_result_not_found(self, edit_service):
        """Test getting a non-existent result."""
        result = edit_service.get_result("non_existent_id")
        assert result is None


class TestEditServiceTextUpdate:
    """Test EditService text updates."""

    def test_update_text(self, edit_service, sample_ocr_result):
        """Test updating text content."""
        edit_service.register_result(sample_ocr_result)

        updated = edit_service.update_text(
            result_id=sample_ocr_result.id,
            new_text="Hello Universe",
            user="test_user",
            notes="Fixed text",
        )

        assert updated.edited_text == "Hello Universe"
        assert updated.edited_by == "test_user"
        assert updated.edited_at is not None

    def test_update_text_not_found(self, edit_service):
        """Test updating non-existent result."""
        with pytest.raises(ValueError, match="OCR result not found"):
            edit_service.update_text(
                result_id="non_existent",
                new_text="New text",
                user="test_user",
            )

    def test_update_text_same_value(self, edit_service, sample_ocr_result):
        """Test updating with same text."""
        edit_service.register_result(sample_ocr_result)

        with pytest.raises(ValueError, match="same as current text"):
            edit_service.update_text(
                result_id=sample_ocr_result.id,
                new_text="Hello World",  # Same as original
                user="test_user",
            )


class TestEditServiceBboxUpdate:
    """Test EditService bounding box updates."""

    def test_update_bbox(self, edit_service, sample_ocr_result):
        """Test updating bounding box."""
        edit_service.register_result(sample_ocr_result)

        new_bbox = make_bbox(20, 30, 110, 60)
        updated = edit_service.update_bbox(
            result_id=sample_ocr_result.id,
            new_bbox=new_bbox,
            user="test_user",
        )

        assert updated.bbox == new_bbox
        assert updated.edited_by == "test_user"

    def test_update_bbox_not_found(self, edit_service):
        """Test updating bbox for non-existent result."""
        with pytest.raises(ValueError, match="OCR result not found"):
            edit_service.update_bbox(
                result_id="non_existent",
                new_bbox=make_bbox(0, 0, 10, 10),
                user="test_user",
            )


class TestEditServiceVerification:
    """Test EditService verification."""

    def test_verify(self, edit_service, sample_ocr_result):
        """Test verifying a result."""
        edit_service.register_result(sample_ocr_result)

        updated = edit_service.verify(
            result_id=sample_ocr_result.id,
            user="test_user",
        )

        assert updated.is_verified is True

    def test_verify_already_verified(self, edit_service, sample_ocr_result):
        """Test verifying an already verified result."""
        edit_service.register_result(sample_ocr_result)
        edit_service.verify(sample_ocr_result.id, "test_user")

        with pytest.raises(ValueError, match="already verified"):
            edit_service.verify(sample_ocr_result.id, "test_user")

    def test_unverify(self, edit_service, sample_ocr_result):
        """Test unverifying a result."""
        edit_service.register_result(sample_ocr_result)
        edit_service.verify(sample_ocr_result.id, "test_user")

        updated = edit_service.unverify(
            result_id=sample_ocr_result.id,
            user="test_user",
        )

        assert updated.is_verified is False

    def test_unverify_not_verified(self, edit_service, sample_ocr_result):
        """Test unverifying a non-verified result."""
        edit_service.register_result(sample_ocr_result)

        with pytest.raises(ValueError, match="already unverified"):
            edit_service.unverify(sample_ocr_result.id, "test_user")


class TestEditServiceHistory:
    """Test EditService history."""

    def test_get_history(self, edit_service, sample_ocr_result):
        """Test getting edit history."""
        edit_service.register_result(sample_ocr_result)

        # Make some edits
        edit_service.update_text(sample_ocr_result.id, "Text 1", "user1")
        edit_service.update_text(sample_ocr_result.id, "Text 2", "user2")

        history = edit_service.get_history(sample_ocr_result.id)

        assert len(history) == 2
        # Most recent first
        assert history[0].new_value == "Text 2"
        assert history[1].new_value == "Text 1"

    def test_get_history_with_limit(self, edit_service, sample_ocr_result):
        """Test getting history with limit."""
        edit_service.register_result(sample_ocr_result)

        # Make edits
        edit_service.update_text(sample_ocr_result.id, "Text 1", "user1")
        edit_service.update_text(sample_ocr_result.id, "Text 2", "user2")
        edit_service.update_text(sample_ocr_result.id, "Text 3", "user3")

        history = edit_service.get_history(sample_ocr_result.id, limit=2)

        assert len(history) == 2

    def test_get_history_with_filter(self, edit_service, sample_ocr_result):
        """Test getting history with action filter."""
        edit_service.register_result(sample_ocr_result)

        edit_service.update_text(sample_ocr_result.id, "New text", "user1")
        edit_service.verify(sample_ocr_result.id, "user2")

        text_history = edit_service.get_history(
            sample_ocr_result.id,
            action_filter=EditAction.TEXT_UPDATE,
        )

        assert len(text_history) == 1
        assert text_history[0].action == EditAction.TEXT_UPDATE


class TestEditServiceRevert:
    """Test EditService revert functionality."""

    def test_revert(self, edit_service, sample_ocr_result):
        """Test reverting to a previous version."""
        edit_service.register_result(sample_ocr_result)

        # Make edits
        edit_service.update_text(sample_ocr_result.id, "Text 1", "user1")
        edit_service.update_text(sample_ocr_result.id, "Text 2", "user2")

        # Revert to version 0 (first edit)
        reverted = edit_service.revert(
            result_id=sample_ocr_result.id,
            version=0,
            user="admin",
        )

        # After revert, the edited_text should be reverted to old_value of version 0
        # which is the original text "Hello World"
        assert reverted.edited_text == "Hello World"

    def test_revert_invalid_version(self, edit_service, sample_ocr_result):
        """Test reverting to invalid version."""
        edit_service.register_result(sample_ocr_result)
        edit_service.update_text(sample_ocr_result.id, "New text", "user1")

        with pytest.raises(ValueError, match="Invalid version"):
            edit_service.revert(sample_ocr_result.id, version=99, user="admin")

    def test_revert_no_history(self, edit_service, sample_ocr_result):
        """Test reverting with no history."""
        edit_service.register_result(sample_ocr_result)

        with pytest.raises(ValueError, match="No edit history found"):
            edit_service.revert(sample_ocr_result.id, version=0, user="admin")


class TestEditServiceStatistics:
    """Test EditService statistics."""

    def test_get_edit_statistics(self, edit_service, sample_ocr_result):
        """Test getting edit statistics."""
        edit_service.register_result(sample_ocr_result)

        # Make various edits
        edit_service.update_text(sample_ocr_result.id, "Text 1", "user1")
        edit_service.update_text(sample_ocr_result.id, "Text 2", "user2")
        edit_service.verify(sample_ocr_result.id, "user1")

        stats = edit_service.get_edit_statistics(sample_ocr_result.id)

        assert stats["total_edits"] == 3
        assert stats["text_edits"] == 2
        assert stats["verifications"] == 1
        assert stats["unique_editors"] == 2

    def test_get_edit_statistics_no_edits(self, edit_service, sample_ocr_result):
        """Test getting statistics with no edits."""
        edit_service.register_result(sample_ocr_result)

        stats = edit_service.get_edit_statistics(sample_ocr_result.id)

        assert stats["total_edits"] == 0


class TestEditServiceAllHistory:
    """Test EditService all history retrieval."""

    def test_get_all_history(self, edit_service):
        """Test getting all history."""
        # Create multiple results
        result1 = OCRResult(
            original_text="Text 1",
            confidence=0.9,
            bbox=make_bbox(0, 0, 10, 10),
        )
        result2 = OCRResult(
            original_text="Text 2",
            confidence=0.9,
            bbox=make_bbox(20, 20, 30, 30),
        )

        edit_service.register_result(result1)
        edit_service.register_result(result2)

        edit_service.update_text(result1.id, "Updated 1", "user1")
        edit_service.update_text(result2.id, "Updated 2", "user2")

        all_history = edit_service.get_all_history()

        assert len(all_history) == 2
        assert result1.id in all_history
        assert result2.id in all_history

    def test_get_all_history_with_user_filter(self, edit_service, sample_ocr_result):
        """Test getting all history filtered by user."""
        edit_service.register_result(sample_ocr_result)

        edit_service.update_text(sample_ocr_result.id, "Text 1", "user1")
        edit_service.update_text(sample_ocr_result.id, "Text 2", "user2")

        user1_history = edit_service.get_all_history(user_filter="user1")

        assert len(user1_history) == 1
        assert sample_ocr_result.id in user1_history
        assert all(h.user_id == "user1" for h in user1_history[sample_ocr_result.id])


class TestLevenshteinDistance:
    """Test Levenshtein distance calculation."""

    def test_same_strings(self):
        """Test distance of same strings."""
        distance = EditService._calculate_levenshtein_distance("hello", "hello")
        assert distance == 0

    def test_different_strings(self):
        """Test distance of different strings."""
        distance = EditService._calculate_levenshtein_distance("hello", "hallo")
        assert distance == 1

    def test_empty_string(self):
        """Test distance with empty string."""
        distance = EditService._calculate_levenshtein_distance("hello", "")
        assert distance == 5

    def test_both_empty(self):
        """Test distance of two empty strings."""
        distance = EditService._calculate_levenshtein_distance("", "")
        assert distance == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
