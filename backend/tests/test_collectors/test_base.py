"""Tests for BaseCollector interface."""

import pytest
from app.collectors.base import BaseCollector


def test_basecollector_is_abstract():
    """Test that BaseCollector cannot be instantiated."""
    with pytest.raises(TypeError):
        BaseCollector()
