"""Closed-loop video QA validator and VLM report schema engine."""

from .captions import CaptionAuditPolicy, CaptionAuditResult, CaptionCue, CaptionIssue, audit_captions
from .critic import ClosedLoopVideoQACritic, VideoAuditInput
from .geometry import (
    SAFE_ZONE_PROFILES,
    BoundingBox,
    FrameAuditResult,
    FrameTelemetry,
    SafeZoneProfile,
    apply_layout_remedy,
    audit_frame_geometry,
)
from .outro import OutroAuditResult, OutroTailSpec, audit_outro_tail
from .schema import REPORT_SCHEMA_VERSION, export_json_schema, validate_qa_report_schema

__all__ = [
    "BoundingBox",
    "CaptionAuditPolicy",
    "CaptionAuditResult",
    "CaptionCue",
    "CaptionIssue",
    "ClosedLoopVideoQACritic",
    "FrameAuditResult",
    "FrameTelemetry",
    "OutroAuditResult",
    "OutroTailSpec",
    "REPORT_SCHEMA_VERSION",
    "SAFE_ZONE_PROFILES",
    "SafeZoneProfile",
    "VideoAuditInput",
    "apply_layout_remedy",
    "audit_captions",
    "audit_frame_geometry",
    "audit_outro_tail",
    "export_json_schema",
    "validate_qa_report_schema",
]

__version__ = "1.0.0"
