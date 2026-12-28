from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class UiResourceReservationEvidenceTests(unittest.TestCase):
    def test_rsx_reserves_the_complete_fixed_ui_cache(self) -> None:
        header = read("platform/ps3/rsx/RsxNativeWorldBackend.hpp")
        self.assertIn("MaxGeometryResources = 577", header)
        self.assertIn("ReservedUiGeometryResources = 129", header)
        self.assertIn("MaxGeometryResources - ReservedUiGeometryResources", header)
        self.assertIn("MaxTextureResources - ReservedUiTextureResources", header)

        bridge_header = read("platform/ps3/osg/OsgMyGuiBridge.hpp")
        self.assertIn("MaxGeometryResidents = 128", bridge_header)
        def literal(source: str, name: str) -> int:
            match = re.search(rf"\b{name}\s*=\s*(\d+)\s*;", source)
            self.assertIsNotNone(match, name)
            return int(match[1])
        total = literal(header, "MaxTextureResources")
        reserved = literal(header, "ReservedUiTextureResources")
        # Capacity may grow, but it must keep the complete GUI cache plus its
        # cursor and dummy texture, and preserve at least the original world allowance.
        self.assertGreaterEqual(reserved, literal(bridge_header, "MaxTextureResidents") + 2)
        self.assertGreaterEqual(total - reserved, 127)

    def test_mygui_uploads_are_classified_as_fixed_ui(self) -> None:
        bridge = read("platform/ps3/osg/OsgMyGuiBridge.cpp")
        self.assertEqual(
            bridge.count("resourceClass = Renderer::NativeResourceClass::FixedUi"),
            5,
        )
        self.assertIn("NativeUiSubmitStatus::GeometryUploadRejected", bridge)
        self.assertIn("NativeUiSubmitStatus::DummyTextureUploadRejected", bridge)
        self.assertIn("NativeUiSubmitStatus::TextureUploadRejected", bridge)
        self.assertIn("NativeUiSubmitStatus::DrawRejected", bridge)

    def test_world_capacity_pressure_evicts_and_retries_only_for_slot_exhaustion(
        self,
    ) -> None:
        sink = read("platform/ps3/osg/OsgNativeResourceSink.cpp")
        self.assertEqual(sink.count("NativeBackendRejectReason::ResidentSlots"), 2)
        self.assertIn("evictGeometryForBackendCapacity(destination)", sink)
        self.assertIn("evictTextureForBackendCapacity(destination, protectedHandle)", sink)
        self.assertIn("geometryCapacityEvictions", sink)
        self.assertIn("textureCapacityEvictions", sink)

    def test_rsx_reports_exact_backend_rejection_reasons(self) -> None:
        backend = read("platform/ps3/rsx/RsxNativeWorldBackend.cpp")
        for reason in (
            "InvalidRequest",
            "RetirementBudget",
            "ResidentSlots",
            "AllocationFailed",
            "AddressTranslationFailed",
            "FrameInactive",
            "ResourceMissing",
            "InvalidPacket",
            "CommandBuffer",
            "TextureBinding",
        ):
            self.assertIn(f"NativeBackendRejectReason::{reason}", backend)

    def test_openmw_exception_includes_stage_and_backend_reason(self) -> None:
        patch = read(
            "overlays/openmw-0.51.0/wp1168-ps3-native-ui-rejection-detail.patch"
        )
        self.assertIn("Native UI packet rejected with status ", patch)
        self.assertIn(" backend reason ", patch)
        self.assertIn("lastBackendRejectReason", patch)


if __name__ == "__main__":
    unittest.main()
