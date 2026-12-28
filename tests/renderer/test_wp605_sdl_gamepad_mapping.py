from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays" / "sdl2-psl1ght-2.31.0" / "wp605-dualshock-gamepad-mapping.patch"
REGISTRATION_OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp605-psl1ght-driver-registration.patch"
)
PAD_INIT_OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp605-psl1ght-pad-init-limit.patch"
)
PAD_INFO_OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp605-psl1ght-pad-info2-detection.patch"
)
PAD_CORRECTNESS_OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp605-psl1ght-port-and-state-correctness.patch"
)
PAD_HOTPLUG_OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp605-psl1ght-hotplug-notification.patch"
)
BUILDER = ROOT / "scripts" / "build-sdl2-external-rsx-wp480.sh"
EVIDENCE = ROOT / "reports" / "dependencies" / "wp605-sdl-gamecontroller-hotplug.json"
REPORT = ROOT / "reports" / "dependencies" / "wp605-sdl-gamecontroller-hotplug.md"
README = ROOT / "README.md"


class SdlGamepadMappingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.registration_overlay = REGISTRATION_OVERLAY.read_text(encoding="utf-8")
        cls.pad_init_overlay = PAD_INIT_OVERLAY.read_text(encoding="utf-8")
        cls.pad_info_overlay = PAD_INFO_OVERLAY.read_text(encoding="utf-8")
        cls.pad_correctness_overlay = PAD_CORRECTNESS_OVERLAY.read_text(
            encoding="utf-8"
        )
        cls.pad_hotplug_overlay = PAD_HOTPLUG_OVERLAY.read_text(encoding="utf-8")
        cls.builder = BUILDER.read_text(encoding="utf-8")
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.report = REPORT.read_text(encoding="utf-8")
        cls.readme = README.read_text(encoding="utf-8")

    def test_playstation_face_buttons_use_sdl_semantics(self) -> None:
        expected = {
            ".a = { EMappingKind_Button, 9 }": "Cross",
            ".b = { EMappingKind_Button, 10 }": "Circle",
            ".x = { EMappingKind_Button, 8 }": "Square",
            ".y = { EMappingKind_Button, 11 }": "Triangle",
        }
        for mapping, _label in expected.items():
            self.assertIn(mapping, self.overlay)

    def test_axes_shoulders_triggers_and_dpad_are_mapped(self) -> None:
        for mapping in (
            ".leftx = { EMappingKind_Axis, 0 }",
            ".lefty = { EMappingKind_Axis, 1 }",
            ".rightx = { EMappingKind_Axis, 2 }",
            ".righty = { EMappingKind_Axis, 3 }",
            ".leftshoulder = { EMappingKind_Button, 13 }",
            ".rightshoulder = { EMappingKind_Button, 12 }",
            ".lefttrigger = { EMappingKind_Button, 15 }",
            ".righttrigger = { EMappingKind_Button, 14 }",
            ".dpup = { EMappingKind_Button, 3 }",
            ".dpdown = { EMappingKind_Button, 1 }",
            ".dpleft = { EMappingKind_Button, 0 }",
            ".dpright = { EMappingKind_Button, 2 }",
        ):
            self.assertIn(mapping, self.overlay)

    def test_backend_advertises_a_gamepad_mapping(self) -> None:
        self.assertIn("+    return SDL_TRUE;", self.overlay)
        self.assertIn(
            ".GetGamepadMapping = SDL_SYS_JoystickGetGamepadMapping",
            self.overlay,
        )

    def test_driver_table_uses_named_callbacks_for_current_sdl(self) -> None:
        for callback in (
            ".Init = SDL_SYS_JoystickInit",
            ".Open = SDL_SYS_JoystickOpen",
            ".Update = SDL_SYS_JoystickUpdate",
            ".Close = SDL_SYS_JoystickClose",
            ".Quit = SDL_SYS_JoystickQuit",
        ):
            self.assertIn(callback, self.overlay)
        self.assertIn(".GetDevicePath = NULL", self.overlay)
        self.assertIn(".RumbleTriggers = NULL", self.overlay)

    def test_psl1ght_driver_is_in_central_sdl_registry(self) -> None:
        self.assertIn("#ifdef SDL_JOYSTICK_PSL1GHT", self.registration_overlay)
        self.assertIn("&SDL_PSL1GHT_JoystickDriver", self.registration_overlay)

    def test_pad_initialization_uses_the_seven_hardware_ports(self) -> None:
        self.assertIn("-\t\tiReturn =  ioPadInit( MAX_PADS) ;", self.pad_init_overlay)
        self.assertIn("+\t\tiReturn =  ioPadInit( MAX_PORT_NUM) ;", self.pad_init_overlay)

    def test_controller_detection_uses_current_pad_info_layout(self) -> None:
        self.assertIn("+\tpadInfo2 padinfo;", self.pad_info_overlay)
        self.assertIn("+\tint iReturn = ioPadGetInfo2(&padinfo);", self.pad_info_overlay)
        self.assertIn("+\t\t\tif( padinfo.port_status[i] & 1U)", self.pad_info_overlay)
        self.assertIn("connected=%u port0=0x%08x", self.pad_info_overlay)

    def test_connected_devices_are_mapped_from_all_seven_ps3_ports(self) -> None:
        self.assertIn("+\t\tfor(i = 0; i < MAX_PORT_NUM; i++)", self.pad_correctness_overlay)
        self.assertIn(
            "+\t\t\t\tjoy_data[numberOfJoysticks].port = (int)i;",
            self.pad_correctness_overlay,
        )
        self.assertIn(
            "+\tif (ioPadGetData(joystick->hwdata->port, &new_pad_data) != 0)",
            self.pad_correctness_overlay,
        )

    def test_pad_state_is_initialized_and_axes_avoid_signed_shift_ub(self) -> None:
        self.assertIn(
            "+    if (!(joystick->hwdata = SDL_calloc(1, sizeof(struct joystick_hwdata))))",
            self.pad_correctness_overlay,
        )
        self.assertIn("+\tSDL_zero(new_pad_data);", self.pad_correctness_overlay)
        self.assertIn(
            "+\t\t\t\t(Sint16)(((int)new_pad_data.btn * 257) - 32768));",
            self.pad_correctness_overlay,
        )
        self.assertNotIn(
            "+\t\tSDL_PrivateJoystickAxis( joystick, (bnum), "
            "((new_pad_data.btn-0x80)<<8)|new_pad_data.btn);",
            self.pad_correctness_overlay,
        )

    def test_late_pad_connection_emits_sdl_hotplug_events(self) -> None:
        self.assertIn(
            "+\t\t\tSDL_PrivateJoystickAdded((SDL_JoystickID)i);",
            self.pad_hotplug_overlay,
        )
        self.assertIn(
            "+\t\t\tSDL_PrivateJoystickRemoved((SDL_JoystickID)i);",
            self.pad_hotplug_overlay,
        )
        self.assertIn("+\tconst Uint32 oldConnectedPorts", self.pad_hotplug_overlay)
        self.assertIn("+\tconnectedPorts = newConnectedPorts;", self.pad_hotplug_overlay)

    def test_hotplug_uses_stable_ps3_port_instance_ids(self) -> None:
        self.assertIn(
            "+    return (SDL_JoystickID)joy_data[device_index].port;",
            self.pad_hotplug_overlay,
        )
        self.assertIn(
            "+    return joy_data[device_index].port;", self.pad_hotplug_overlay
        )
        self.assertIn(
            "SDL_SYS_JoystickGetDeviceSteamVirtualGamepadSlot",
            self.pad_hotplug_overlay,
        )
        self.assertIn("+    return -1;", self.pad_hotplug_overlay)

    def test_open_callbacks_are_non_null_for_required_sdl_fields(self) -> None:
        self.assertIn(
            "+SDL_SYS_JoystickGetDevicePath(int device_index)",
            self.pad_hotplug_overlay,
        )
        self.assertIn(
            "+    .GetDevicePath = SDL_SYS_JoystickGetDevicePath,",
            self.pad_hotplug_overlay,
        )
        self.assertIn(
            ".GetDevicePath = SDL_SYS_JoystickGetDevicePath", self.builder
        )

    def test_hotplug_logging_only_reports_topology_changes(self) -> None:
        self.assertIn("Pad topology max=%u", self.pad_hotplug_overlay)
        self.assertIn("-\tpdprintf(\"\\tGot info2 rc=", self.pad_hotplug_overlay)
        self.assertNotIn("+\tpdprintf(\"\\tGot info2 rc=", self.pad_hotplug_overlay)

    def test_builder_applies_and_gates_mapping_overlay(self) -> None:
        self.assertIn('if [[ ! -e "${source_dir}/.git" ]]', self.builder)
        self.assertIn("wp605-dualshock-gamepad-mapping.patch", self.builder)
        self.assertIn("apply_overlay 'WP-605'", self.builder)
        self.assertIn("apply_overlay 'WP-605 registration'", self.builder)
        self.assertIn("apply_overlay 'WP-605 pad-init limit'", self.builder)
        self.assertIn("apply_overlay 'WP-605 pad-info2 detection'", self.builder)
        self.assertIn(
            "apply_overlay 'WP-605 pad port/state correctness'", self.builder
        )
        self.assertIn(
            "apply_overlay 'WP-605 pad hotplug notification'", self.builder
        )
        self.assertIn(".a = { EMappingKind_Button, 9 }", self.builder)
        self.assertIn(
            ".GetGamepadMapping = SDL_SYS_JoystickGetGamepadMapping",
            self.builder,
        )
        self.assertIn("wp480-wp605-sha256.txt", self.builder)
        self.assertIn("central joystick registry does not reference PSL1GHT", self.builder)
        self.assertIn("ioPadInit( MAX_PORT_NUM)", self.builder)
        self.assertIn("passes the 127-entry storage limit to cellPadInit", self.builder)
        self.assertIn("ioPadGetInfo2(&padinfo)", self.builder)
        self.assertIn("still uses the legacy pad-info layout", self.builder)
        self.assertIn("for(i = 0; i < MAX_PORT_NUM; i++)", self.builder)
        self.assertIn("SDL_calloc(1, sizeof(struct joystick_hwdata))", self.builder)
        self.assertIn(
            "ioPadGetData(joystick->hwdata->port, &new_pad_data)", self.builder
        )
        self.assertIn("SDL_PrivateJoystickAdded((SDL_JoystickID)i)", self.builder)
        self.assertIn("SDL_PrivateJoystickRemoved((SDL_JoystickID)i)", self.builder)
        self.assertIn("still logs pad topology on every event poll", self.builder)

    def test_runtime_evidence_records_late_open_without_overclaiming_input(self) -> None:
        self.assertEqual(self.evidence["work_package"], "WP-605")
        controlled = self.evidence["runtime_evidence"]["passing_controlled_run"]
        extended = self.evidence["runtime_evidence"]["passing_extended_window"]
        self.assertEqual(controlled["fatal_lines"], 0)
        self.assertEqual(extended["fatal_lines"], 0)
        self.assertTrue(controlled["config_unchanged"])
        self.assertTrue(extended["config_unchanged"])
        self.assertEqual(controlled["topology_transitions"], 1)
        self.assertEqual(controlled["per_frame_info2_log_lines"], 0)
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["late_gamecontroller_open_path_completed"])
        self.assertFalse(boundary["physical_xinput_button_response_confirmed"])
        self.assertFalse(boundary["physical_console_confirmed"])

    def test_report_and_readme_state_the_wp605_boundary(self) -> None:
        self.assertIn("pre-game launcher uses a separate native", self.report)
        self.assertIn("Physical XInput button response", self.report)
        self.assertIn("WP-605 then brings the PSL1GHT pad backend", self.readme)


if __name__ == "__main__":
    unittest.main()
