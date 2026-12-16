"""9:16 / 4:5 mobile safe-zone geometry validator and facial occlusion checker."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned pixel bounding box `(x_min, y_min, x_max, y_max)`."""

    x_min: int
    y_min: int
    x_max: int
    y_max: int

    def __post_init__(self) -> None:
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError(f"Invalid bounding box coordinates: {self}")

    @property
    def width(self) -> int:
        return self.x_max - self.x_min

    @property
    def height(self) -> int:
        return self.y_max - self.y_min

    @property
    def area(self) -> int:
        return self.width * self.height

    @property
    def center_x(self) -> float:
        return (self.x_min + self.x_max) / 2.0

    def intersection_area(self, other: "BoundingBox") -> int:
        ix_min = max(self.x_min, other.x_min)
        iy_min = max(self.y_min, other.y_min)
        ix_max = min(self.x_max, other.x_max)
        iy_max = min(self.y_max, other.y_max)
        if ix_max <= ix_min or iy_max <= iy_min:
            return 0
        return (ix_max - ix_min) * (iy_max - iy_min)

    def intersects(self, other: "BoundingBox", margin_px: int = 0) -> bool:
        return not (
            self.x_max + margin_px <= other.x_min
            or self.x_min - margin_px >= other.x_max
            or self.y_max + margin_px <= other.y_min
            or self.y_min - margin_px >= other.y_max
        )


@dataclass(frozen=True)
class SafeZoneProfile:
    """Platform-agnostic canvas safe-zone envelope."""

    name: str
    canvas_w: int
    canvas_h: int
    safe_x_min: int
    safe_x_max: int
    safe_y_min: int
    safe_y_max: int


SAFE_ZONE_PROFILES: Dict[str, SafeZoneProfile] = {
    # 9:16 vertical short-form with top status/camera inset and bottom chrome clearance
    "mobile_9_16": SafeZoneProfile(
        name="mobile_9_16",
        canvas_w=1080,
        canvas_h=1920,
        safe_x_min=48,
        safe_x_max=1032,
        safe_y_min=220,
        safe_y_max=1580,
    ),
    # 4:5 centered feed-safe crop envelope inside a 1080x1920 vertical master
    "feed_4_5_in_9_16": SafeZoneProfile(
        name="feed_4_5_in_9_16",
        canvas_w=1080,
        canvas_h=1920,
        safe_x_min=48,
        safe_x_max=1032,
        safe_y_min=305,
        safe_y_max=1615,
    ),
    # 16:9 widescreen broadcast title-safe envelope (90% inner zone)
    "broadcast_16_9": SafeZoneProfile(
        name="broadcast_16_9",
        canvas_w=1920,
        canvas_h=1080,
        safe_x_min=96,
        safe_x_max=1824,
        safe_y_min=54,
        safe_y_max=1026,
    ),
}


@dataclass(frozen=True)
class FrameTelemetry:
    """Extracted geometric telemetry for a single inspected video frame."""

    frame_index: int
    timestamp_sec: float
    profile_name: str = "feed_4_5_in_9_16"
    face_boxes: List[BoundingBox] = field(default_factory=lambda: [BoundingBox(280, 340, 800, 920)])
    hud_box: Optional[BoundingBox] = field(default_factory=lambda: BoundingBox(80, 1000, 1000, 1210))
    subtitle_box: Optional[BoundingBox] = field(default_factory=lambda: BoundingBox(90, 1230, 990, 1515))
    min_text_padding_px: int = 22
    highlight_baseline_delta_px: int = 1
    face_clearance_px: int = 12


@dataclass(frozen=True)
class FrameAuditResult:
    """Per-frame pass/fail breakdown across all 6 visual geometry invariants."""

    frame_index: int
    timestamp_sec: float
    profile_name: str
    passed: bool
    face_occlusion_clear: bool
    text_box_padding_clear: bool
    underline_highlight_aligned: bool
    product_or_card_uncropped: bool
    safe_zone_and_spacing_clear: bool
    visual_hierarchy_and_centering: bool
    notes: str


def _resolve_profile(profile_name: str) -> SafeZoneProfile:
    if profile_name not in SAFE_ZONE_PROFILES:
        raise ValueError(f"Unknown safe-zone profile {profile_name!r}; expected one of {sorted(SAFE_ZONE_PROFILES)}")
    return SAFE_ZONE_PROFILES[profile_name]


def audit_frame_geometry(ft: FrameTelemetry) -> Tuple[FrameAuditResult, List[Dict[str, Any]]]:
    """Validate a frame against 6 deterministic layout and occlusion invariants."""
    profile = _resolve_profile(ft.profile_name)
    remedies: List[Dict[str, Any]] = []

    active_overlays = [box for box in (ft.hud_box, ft.subtitle_box) if box is not None]

    # 1. Facial occlusion check (with configurable clearance margin)
    face_clear = True
    max_face_bottom = 0
    for face in ft.face_boxes:
        max_face_bottom = max(max_face_bottom, face.y_max)
        for overlay in active_overlays:
            if overlay.intersects(face, margin_px=ft.face_clearance_px):
                face_clear = False
    if not face_clear and ft.hud_box is not None:
        shift_y = max(0, max_face_bottom + ft.face_clearance_px + 8 - ft.hud_box.y_min)
        remedies.append({"frame_index": ft.frame_index, "action": "shift_hud_down_px", "value": shift_y})

    # 2. Internal typography padding check (>= 16px)
    padding_clear = ft.min_text_padding_px >= 16
    if not padding_clear:
        remedies.append({"frame_index": ft.frame_index, "action": "increase_text_padding_px", "value": 16})

    # 3. Kinetic highlight baseline alignment (<= 3px drift)
    hl_aligned = abs(ft.highlight_baseline_delta_px) <= 3
    if not hl_aligned:
        remedies.append(
            {
                "frame_index": ft.frame_index,
                "action": "adjust_highlight_offset_px",
                "value": -ft.highlight_baseline_delta_px,
            }
        )

    # 4. Uncropped horizontal canvas bounds (>= 24px edge bleed margin)
    uncropped = all(
        box.x_min >= 24 and box.x_max <= profile.canvas_w - 24 and box.y_min >= 0 and box.y_max <= profile.canvas_h
        for box in active_overlays
    )
    if not uncropped:
        remedies.append(
            {
                "frame_index": ft.frame_index,
                "action": "inset_horizontal_margins_px",
                "value": profile.safe_x_min,
            }
        )

    # 5. Safe-zone envelope & inter-container vertical spacing (>= 12px)
    safe_bounds_ok = all(
        box.x_min >= profile.safe_x_min
        and box.x_max <= profile.safe_x_max
        and box.y_min >= profile.safe_y_min
        and box.y_max <= profile.safe_y_max
        for box in active_overlays
    )
    spacing_ok = True
    gap_px: Optional[int] = None
    if ft.hud_box is not None and ft.subtitle_box is not None:
        gap_px = ft.subtitle_box.y_min - ft.hud_box.y_max
        spacing_ok = gap_px >= 12
    safe_clear = safe_bounds_ok and spacing_ok
    if not safe_clear:
        remedies.append(
            {
                "frame_index": ft.frame_index,
                "action": "enforce_safe_zone_bounds",
                "profile": profile.name,
                "gap_px": gap_px,
            }
        )

    # 6. Optical horizontal centering (<= 4px tolerance)
    target_cx = profile.canvas_w / 2.0
    centered = all(abs(box.center_x - target_cx) <= 4.0 for box in active_overlays)
    if not centered:
        remedies.append({"frame_index": ft.frame_index, "action": "recenter_containers_x", "target_cx": target_cx})

    passed = all((face_clear, padding_clear, hl_aligned, uncropped, safe_clear, centered))
    note = "All 6 frame invariants passed." if passed else f"Failed invariants; {len(remedies)} remedy action(s) emitted."

    return (
        FrameAuditResult(
            frame_index=ft.frame_index,
            timestamp_sec=ft.timestamp_sec,
            profile_name=profile.name,
            passed=passed,
            face_occlusion_clear=face_clear,
            text_box_padding_clear=padding_clear,
            underline_highlight_aligned=hl_aligned,
            product_or_card_uncropped=uncropped,
            safe_zone_and_spacing_clear=safe_clear,
            visual_hierarchy_and_centering=centered,
            notes=note,
        ),
        remedies,
    )


def apply_layout_remedy(ft: FrameTelemetry) -> FrameTelemetry:
    """Closed-loop deterministic self-healing pass for frame layout geometry."""
    profile = _resolve_profile(ft.profile_name)
    max_face_y = max((b.y_max for b in ft.face_boxes), default=profile.safe_y_min)
    margin_x = max(80, profile.safe_x_min)

    new_hud: Optional[BoundingBox] = None
    new_sub: Optional[BoundingBox] = None
    cursor_y = max(profile.safe_y_min, max_face_y + ft.face_clearance_px + 8)

    if ft.hud_box is not None:
        hud_h = min(ft.hud_box.height, 210)
        hud_y_max = min(profile.safe_y_max - 160, cursor_y + hud_h)
        if hud_y_max <= cursor_y:
            cursor_y = max(profile.safe_y_min, profile.safe_y_max - 360)
            hud_y_max = cursor_y + min(180, hud_h)
        new_hud = BoundingBox(margin_x, cursor_y, profile.canvas_w - margin_x, hud_y_max)
        cursor_y = hud_y_max + 16

    if ft.subtitle_box is not None:
        sub_h = min(ft.subtitle_box.height, max(80, profile.safe_y_max - cursor_y))
        sub_y_max = min(profile.safe_y_max, cursor_y + sub_h)
        sub_y_min = min(cursor_y, sub_y_max - 40)
        new_sub = BoundingBox(margin_x + 10, sub_y_min, profile.canvas_w - (margin_x + 10), sub_y_max)

    return FrameTelemetry(
        frame_index=ft.frame_index,
        timestamp_sec=ft.timestamp_sec,
        profile_name=ft.profile_name,
        face_boxes=list(ft.face_boxes),
        hud_box=new_hud,
        subtitle_box=new_sub,
        min_text_padding_px=max(22, ft.min_text_padding_px),
        highlight_baseline_delta_px=0,
        face_clearance_px=ft.face_clearance_px,
    )
