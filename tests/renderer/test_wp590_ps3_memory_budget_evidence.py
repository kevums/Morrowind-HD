from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / "upstream" / "openmw"
OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp590-disable-ps3-common-asset-preload.patch"
)
AUDIO_OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp595-ps3-audio-stream-low-memory-fallback.patch"
)
STAGING_OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp600-ps3-reuse-ui-and-audio-staging.patch"
)
HEAP_OVERLAY = (
    ROOT
    / "overlays"
    / "psl1ght-e965e3d8"
    / "wp600-64k-heap-pages.patch"
)
HEAP_BUILDER = ROOT / "scripts" / "build-64k-heap-runtime-prefix-wp600.sh"
RSX_CONTEXT = ROOT / "platform" / "ps3" / "rsx" / "RsxContext.hpp"
RSX_DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
PREGAME_DISPLAY = ROOT / "platform" / "ps3" / "frontend" / "Ps3CpuDisplay.cpp"
WORLD_SINK = ROOT / "platform" / "ps3" / "osg" / "OsgNativeResourceSink.cpp"
UI_SINK = ROOT / "platform" / "ps3" / "osg" / "OsgMyGuiBridge.cpp"


class Ps3MemoryBudgetEvidenceTest(unittest.TestCase):
    def test_overlay_is_scoped_to_psl1ght_and_on_demand_loading(self) -> None:
        text = OVERLAY.read_text(encoding="utf-8")
        self.assertIn("#ifdef __PSL1GHT__", text)
        self.assertIn("load these assets on demand instead", text)
        self.assertIn("void RenderingManager::preloadCommonAssets()", text)

    def test_overlay_applies_to_pinned_openmw_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp) / "openmw"
            subprocess.run(
                ["git", "clone", "--quiet", "--no-hardlinks", str(UPSTREAM), str(work)],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(work), "apply", "--check", str(OVERLAY)],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(work), "apply", "--check", str(AUDIO_OVERLAY)],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(work), "apply", str(AUDIO_OVERLAY)],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(work), "apply", "--check", str(STAGING_OVERLAY)],
                check=True,
            )

    def test_audio_allocation_failure_uses_a_fixed_ps3_fallback(self) -> None:
        text = AUDIO_OVERLAY.read_text(encoding="utf-8")
        self.assertIn("catch (const std::bad_alloc&)", text)
        self.assertIn("#ifdef __PSL1GHT__", text)
        self.assertIn("std::fputs", text)
        self.assertIn("mIsFinished = true", text)

    def test_ps3_audio_and_ui_staging_are_reused(self) -> None:
        text = STAGING_OVERLAY.read_text(encoding="utf-8")
        self.assertIn("std::vector<char> mDecodeBuffer", text)
        self.assertIn("std::vector<char>& data = mDecodeBuffer", text)
        self.assertIn("static const int sNumBuffers = 1", text)
        self.assertIn("static constexpr unsigned int sBufferCount = 1", text)
        self.assertIn("% sBufferCount", text)

    def test_psl1ght_heap_uses_64k_physical_pages(self) -> None:
        overlay = HEAP_OVERLAY.read_text(encoding="utf-8")
        builder = HEAP_BUILDER.read_text(encoding="utf-8")
        self.assertIn("#define MEM_NUM_PAGES", overlay)
        self.assertIn("4096", overlay)
        self.assertIn("(64*1024)", overlay)
        self.assertEqual(overlay.count("SYS_MEMORY_PAGE_SIZE_64K"), 2)
        self.assertIn("expected_librt", builder)
        self.assertIn("git -C \"${pristine}\" apply \"${early_patch}\"", builder)
        self.assertIn("git -C \"${pristine}\" apply \"${heap_patch}\"", builder)
        self.assertIn("WP600_HEAP_PAGE_BYTES 65536", builder)

    def test_rsx_host_memory_budget_preserves_command_headroom(self) -> None:
        text = RSX_CONTEXT.read_text(encoding="utf-8")
        self.assertIn("ContextCommandBufferBytes\n        = 1024U * 1024U", text)
        self.assertIn(
            "ContextHostMemoryBytes\n        = 2U * 1024U * 1024U", text
        )
        self.assertIn("ContextCommandBufferBytes < ContextHostMemoryBytes", text)
        self.assertIn("sysMemoryAllocate(ContextHostMemoryBytes", text)
        self.assertIn("SYS_MEMORY_PAGE_SIZE_1M", text)
        self.assertIn("sysMemoryFree", text)

    def test_rsx_context_memory_bypasses_the_64k_newlib_heap(self) -> None:
        device = RSX_DEVICE.read_text(encoding="utf-8")
        pregame = PREGAME_DISPLAY.read_text(encoding="utf-8")
        self.assertIn("mHostMemory = allocateContextHostMemory()", device)
        self.assertIn("releaseContextHostMemory(mHostMemory)", device)
        self.assertIn("mHostMemory = Rsx::allocateContextHostMemory()", pregame)
        self.assertIn("Rsx::releaseContextHostMemory(mHostMemory)", pregame)
        self.assertNotIn("mHostMemory = memalign", device)
        self.assertNotIn("mHostMemory = memalign", pregame)

    def test_probe_readback_is_not_reserved_by_game_runtime(self) -> None:
        text = RSX_DEVICE.read_text(encoding="utf-8")
        initialize = text[text.index("bool RsxRenderDevice::initialize()") :]
        initialize = initialize[: initialize.index("bool RsxRenderDevice::beginFrame()")]
        self.assertNotIn('requireStage(initializeReadback(), "readback")', initialize)
        self.assertIn("frameCount == 0 || !initializeReadback()", text)
        self.assertIn("if (mReadbackBuffer != nullptr)", text)

    def test_resource_lowering_reuses_small_staging_vectors_without_retaining_large_textures(self) -> None:
        world = WORLD_SINK.read_text(encoding="utf-8")
        ui = UI_SINK.read_text(encoding="utf-8")
        self.assertIn("mStagedVertices.resize(plan.vertexCount)", world)
        self.assertIn("mStagedPixels.resize", world)
        self.assertIn("mStagedVertices.resize(vertexCount)", ui)
        self.assertIn("mStagedPixels.resize", ui)
        self.assertIn("RetainedTextureStagingBytes = 256U * 1024U", world)
        self.assertIn("RetainedTextureStagingBytes = 256U * 1024U", ui)
        self.assertIn("releaseOversizedTextureStaging(mStagedPixels)", world)
        self.assertIn("releaseOversizedTextureStaging(mStagedPixels)", ui)
        self.assertIn("std::vector<std::uint32_t>().swap(pixels)", world)
        self.assertIn("std::vector<std::uint32_t>().swap(pixels)", ui)
        self.assertLess(
            world.index("releaseOversizedTextureStaging(mStagedPixels)"),
            world.index(
                "if (!uploaded || handle == InvalidNativeResource)",
                world.index("releaseOversizedTextureStaging(mStagedPixels)"),
            ),
        )
        self.assertLess(
            ui.index("releaseOversizedTextureStaging(mStagedPixels)"),
            ui.index("if (!uploaded || handle == Renderer::InvalidNativeResource)"),
        )
        self.assertNotIn("std::vector<NativeWorldVertex> vertices;", world)
        self.assertNotIn("std::vector<Renderer::NativeWorldVertex> lowered;", ui)

    def test_transient_ui_cache_evicts_instead_of_terminating_the_menu(self) -> None:
        ui = UI_SINK.read_text(encoding="utf-8")
        self.assertIn("mGeometryEvictionCursor", ui)
        self.assertIn("mBackend->releaseGeometry(destination->handle)", ui)
        self.assertIn("mTextureEvictionCursor", ui)
        self.assertIn("mBackend->releaseTexture(destination->handle)", ui)
        self.assertNotIn("reject(NativeUiSubmitStatus::ResourceCacheFull)", ui)

    def test_ui_cache_observes_transient_osg_resources_without_retaining_them(self) -> None:
        header = (ROOT / "platform" / "ps3" / "osg" / "OsgMyGuiBridge.hpp").read_text(
            encoding="utf-8"
        )
        ui = UI_SINK.read_text(encoding="utf-8")
        self.assertIn("osg::observer_ptr<const osg::Array> array", header)
        self.assertIn("!entry.array.valid()", ui)
        self.assertIn("!entry.texture.valid() || !entry.image.valid()", ui)


if __name__ == "__main__":
    unittest.main()
