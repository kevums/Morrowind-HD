from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp800NativeWorldFrameReadbackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.header = (ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp").read_text(
            encoding="utf-8"
        )
        cls.resource_sink = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.legacy_sink = (
            ROOT / "platform/ps3/rsx/LegacyGlRsxCommandSink.cpp"
        ).read_text(encoding="utf-8")
        cls.legacy_sink_header = (
            ROOT / "platform/ps3/rsx/LegacyGlRsxCommandSink.hpp"
        ).read_text(encoding="utf-8")

    def test_readback_is_sentinel_gated_and_one_shot(self) -> None:
        self.assertIn(
            "/app_home/openmw/wp800-native-world-readback.enabled",
            self.source,
        )
        self.assertIn("mNativeWorldReadbackRequested", self.source)
        self.assertIn("mNativeWorldReadbackReported", self.source)
        self.assertIn("!mNativeWorldReadbackReported", self.source)
        initialize = self.source[self.source.index("bool RsxRenderDevice::initialize()") :]
        initialize = initialize[: initialize.index("bool RsxRenderDevice::beginFrame()")]
        self.assertIn(
            "const bool readbackReady = (mNativeWorldReadbackRequested", initialize
        )
        self.assertIn("&& initializeReadback();", initialize)
        self.assertIn(
            "ready=%u deferred=%u bytes=%llu mapped_bytes=%llu", self.source
        )
        self.assertIn(
            "mNativeWorldReadbackRequested && !nativeWorldReadbackReady",
            initialize,
        )
        self.assertIn("bool mNativeWorldReadbackRequested = false;", self.header)
        self.assertIn("bool mNativeWorldReadbackReported = false;", self.header)

    def test_readback_uses_the_exact_filtered_buffer_before_flip(self) -> None:
        filter_ready = self.source.index('3, "filter_ready"')
        capture = self.source.index("captureNativeWorldFrame(presentedBuffer)")
        flip = self.source.index("if (!present())", capture)
        self.assertLess(filter_ready, capture)
        self.assertLess(capture, flip)
        capture_body = self.source[self.source.index(
            "bool RsxRenderDevice::captureNativeWorldFrame"
        ):]
        self.assertIn("if (!initializeReadback())", capture_body)
        self.assertIn("waitForIdle();", capture_body)
        self.assertIn("sourceY += rowsPerTransfer", capture_body)
        self.assertIn("mFrameBuffers[bufferIndex].offset", capture_body)
        self.assertIn("flushReadbackCache();", capture_body)

    def test_readback_uses_lv2_pages_accepted_by_the_rsx_io_mapper(self) -> None:
        self.assertIn("sysMemoryAllocate(mReadbackMappedBytes", self.source)
        self.assertIn("SYS_MEMORY_PAGE_SIZE_1M", self.source)
        self.assertIn("mReadbackSystemAllocated = true", self.source)
        self.assertIn("sysMemoryFree(static_cast<sys_mem_addr_t>", self.source)
        self.assertIn("bool mReadbackSystemAllocated = false;", self.header)

    def test_owner_world_readback_uses_one_page_tiled_staging(self) -> None:
        self.assertIn("mReadbackBytes = IoMappingAlignment;", self.source)
        self.assertIn("mReadbackMappedBytes = IoMappingAlignment;", self.source)
        initialize = self.source[self.source.index("bool RsxRenderDevice::initialize()") :]
        initialize = initialize[: initialize.index("bool RsxRenderDevice::beginFrame()")]
        self.assertIn("initializeReadback()", initialize)
        self.assertIn("sourceOffset, sourcePitch, 0, sourceY", self.source)
        self.assertIn("std::uint32_t sourceY = 0", self.header)
        self.assertIn("mReadbackBytes / mReadbackPitch", self.source)
        self.assertIn('status = "readback_tile_capacity_invalid"', self.source)

    def test_owner_world_releases_the_readback_page_after_capture(self) -> None:
        capture_body = self.source[self.source.index(
            "bool RsxRenderDevice::captureNativeWorldFrame"
        ):]
        capture_body = capture_body[: capture_body.index(
            "Renderer::NativeFrameSurface RsxRenderDevice::frameSurface"
        )]
        self.assertIn("const bool released = releaseReadback();", capture_body)
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_READBACK_RELEASE", capture_body)
        self.assertIn("bool RsxRenderDevice::releaseReadback()", self.source)
        self.assertIn("gcmUnmapEaIoAddress(mReadbackBuffer)", self.source)
        self.assertIn("sysMemoryFree(static_cast<sys_mem_addr_t>", self.source)
        self.assertIn("bool releaseReadback();", self.header)

    def test_mono_world_frame_clears_color_and_depth_before_drawing(self) -> None:
        begin_frame = self.source.index("bool RsxRenderDevice::beginFrame()")
        begin_world = self.source.index("mNativeWorld.beginWorldFrame(", begin_frame)
        body = self.source[begin_frame:begin_world]
        mono_branch = body[body.index("else\n        {"):]
        self.assertIn("setSurface(mRenderIndex);", mono_branch)
        self.assertIn("setDrawState();", mono_branch)
        self.assertIn("rsxSetClearColor(mContext, ClearColor);", mono_branch)
        self.assertIn("rsxSetClearDepthStencil(mContext, 0xffffffffU);", mono_branch)
        self.assertIn("GCM_CLEAR_S | GCM_CLEAR_Z", mono_branch)
        self.assertEqual(1, body.count("clearStereoEyeTargets();"))

    def test_readback_writes_full_ppm_and_durable_metadata(self) -> None:
        self.assertIn(
            "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_frame.ppm",
            self.source,
        )
        self.assertIn(
            "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_readback.txt",
            self.source,
        )
        self.assertIn('std::fprintf(image, "P6\\n%u %u\\n255\\n"', self.source)
        self.assertIn("pixelCount * 3U", self.source)
        for field in (
            "different=%llu",
            "nonblack=%llu",
            "bright=%llu",
            "min_luma=%u",
            "max_luma=%u",
            "world_height=%u",
            "world_nonblack=%llu",
            "world_bright=%llu",
            "world_min_luma=%u",
            "world_max_luma=%u",
            "image_hash=%016llx",
            "image_bytes=%llu",
            "image_written=%u",
            "passed=%u",
            "alternate_buffer=%u",
            "alternate_first=0x%08x",
            "alternate_different=%llu",
            "shadow_first=0x%08x",
            "shadow_different=%llu",
            "depth_first=0x%08x",
            "depth_different=%llu",
        ):
            self.assertIn(field, self.source)

    def test_uniform_or_missing_image_cannot_pass(self) -> None:
        self.assertIn("imageWritten && differentFromFirst != 0", self.source)
        self.assertIn("nonBlackPixels != 0 && maximumLuma > minimumLuma", self.source)
        self.assertIn("worldRegionNonBlackPixels != 0", self.source)
        self.assertIn("worldRegionMaximumLuma > worldRegionMinimumLuma", self.source)
        self.assertIn('? "captured" : "world_region_empty"', self.source)
        self.assertIn("const bool result = markerWritten && passed;", self.source)
        self.assertIn("return result;", self.source)

    def test_first_world_draw_trace_is_wp800_sentinel_gated(self) -> None:
        self.assertIn(
            "/app_home/openmw/wp800-native-world-readback.enabled",
            self.resource_sink,
        )
        self.assertIn(
            "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_draw.txt",
            self.resource_sink,
        )
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_DRAW schema=1", self.resource_sink)
        self.assertIn("clip%u=0x%08x,0x%08x,0x%08x,0x%08x", self.resource_sink)
        self.assertIn("std::memcpy(&result, &value", self.resource_sink)
        self.assertIn("projection=", self.resource_sink)
        self.assertIn("model_view=", self.resource_sink)
        self.assertIn("wp800ReadbackDiagnosticEnabled()", self.resource_sink)
        self.assertIn("texture_first=%02x,%02x,%02x,%02x", self.resource_sink)
        self.assertIn("fog_start=0x%08x fog_scale=0x%08x", self.resource_sink)

    def test_zero_light_world_draw_uploads_a_finite_placeholder_direction(self) -> None:
        self.assertIn(
            "SafeZeroDirection[4] = { 0.f, 0.f, 1.f, 0.f }",
            self.backend,
        )

    def test_legacy_clear_cannot_erase_a_submitted_native_world(self) -> None:
        self.assertIn(
            "mGameFrameWorldDrawBaseline = mNativeWorld.stats().worldDrawsSubmitted",
            self.source,
        )
        self.assertIn(
            "worldDraws > mDevice.mGameFrameWorldDrawBaseline",
            self.legacy_sink,
        )
        self.assertIn(
            "OPENMW_PS3_LEGACY_CLEAR_SUPPRESSED schema=1",
            self.legacy_sink,
        )
        self.assertIn("return true;", self.legacy_sink)
        self.assertIn(
            "suppressedClearsAfterNativeWorld",
            self.legacy_sink_header,
        )
        self.assertIn(
            ": (index == 0 ? SafeZeroDirection : Zero)",
            self.backend,
        )



if __name__ == "__main__":
    unittest.main()
