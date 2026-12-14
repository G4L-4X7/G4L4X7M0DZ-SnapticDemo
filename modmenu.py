import traceback
import frida
import dearpygui.dearpygui as gui

try:
    session = frida.attach("snaptic.exe")
    with open("_agent.js", "r", encoding="utf-8") as f:
        script = session.create_script(f.read())

    live_coords = {"x": 0.0, "y": 0.0, "z": 0.0}
    saved_waypoint = {"x": 0.0, "y": 0.0, "z": 0.0}

    def log_to_ui(text):
        if gui.does_item_exist("frida_log"):
            current = gui.get_value("frida_log")
            gui.set_value("frida_log", f"{current}\n{text}".strip())

    def on_message(message, data):
        if message["type"] == "send":
            payload = message["payload"]
            if isinstance(payload, dict) and payload.get("type") == "coords":
                live_coords["x"] = float(payload["x"])
                live_coords["y"] = float(payload["y"])
                live_coords["z"] = float(payload["z"])
                if gui.does_item_exist("coords_text"):
                    gui.set_value(
                        "coords_text",
                        f"Pos -> X: {payload['x']} | Y: {payload['y']} | Z: {payload['z']}"
                    )
            else:
                log_to_ui(f"[Frida] {payload}")
        elif message["type"] == "error":
            log_to_ui(f"[Error] {message['stack']}")
            print("[Frida Error]", message["stack"])

    script.on("message", on_message)
    script.load()

    def safe_rpc(func_name, *args):
        try:
            fn = getattr(script.exports_sync, func_name, None)
            if fn:
                fn(*args)
            else:
                log_to_ui(f"[Info] '{func_name}' not found in mod.ts")
        except Exception as e:
            log_to_ui(f"[RPC Error] {e}")

    def on_speed_change(sender, app_data):
        safe_rpc("set_speed", app_data)

    def on_fly_toggle(sender, app_data):
        safe_rpc("set_fly", app_data)

    def on_moon_gravity_toggle(sender, app_data):
        safe_rpc("set_moon_gravity", app_data)

    def on_reset_lock():
        safe_rpc("reset_player_lock")
        log_to_ui("[Frida] Player lock reset. Walk/jump once to re-lock.")

    def on_teleport_click():
        x = gui.get_value("input_x")
        y = gui.get_value("input_y")
        z = gui.get_value("input_z")
        safe_rpc("teleport", x, y, z)

    def on_copy_current():
        gui.set_value("input_x", live_coords["x"])
        gui.set_value("input_y", live_coords["y"])
        gui.set_value("input_z", live_coords["z"])

    def on_save_waypoint():
        saved_waypoint["x"] = live_coords["x"]
        saved_waypoint["y"] = live_coords["y"]
        saved_waypoint["z"] = live_coords["z"]
        gui.set_value(
            "waypoint_text",
            f"Saved Waypoint: ({saved_waypoint['x']}, {saved_waypoint['y']}, {saved_waypoint['z']})"
        )
        log_to_ui(f"[Waypoint] Saved at {saved_waypoint}")

    def on_load_waypoint():
        gui.set_value("input_x", saved_waypoint["x"])
        gui.set_value("input_y", saved_waypoint["y"])
        gui.set_value("input_z", saved_waypoint["z"])
        safe_rpc("teleport", saved_waypoint["x"], saved_waypoint["y"], saved_waypoint["z"])

    gui.create_context()

    with gui.window(label="SNAPTIC Demo - Dear ImACheater", tag="main_window", width=430, height=370):
        gui.add_text("Dear ImACheater - Snaptic")
        gui.add_text("X: 0.00 | Y: 0.00 | Z: 0.00", tag="coords_text", color=(0, 255, 180))
        gui.add_separator()

        with gui.tab_bar():
            with gui.tab(label="Physics"):
                gui.add_slider_float(
                    label="SpeedHack",
                    default_value=1.0,
                    min_value=0.5,
                    max_value=6.0,
                    callback=on_speed_change
                )
                gui.add_checkbox(label="Fly Hack", callback=on_fly_toggle)
                gui.add_checkbox(label="Moon Gravity", callback=on_moon_gravity_toggle)
                gui.add_separator()
                gui.add_button(label="Re-Lock Player", callback=on_reset_lock)

            with gui.tab(label="3D Teleporter"):
                gui.add_input_float(label="Target X", tag="input_x", default_value=0.0, step=1.0)
                gui.add_input_float(label="Target Y", tag="input_y", default_value=0.0, step=1.0)
                gui.add_input_float(label="Target Z", tag="input_z", default_value=0.0, step=1.0)

                with gui.group(horizontal=True):
                    gui.add_button(label="Teleport Now", callback=on_teleport_click)
                    gui.add_button(label="Copy Current Pos", callback=on_copy_current)

                gui.add_separator()
                gui.add_text("Saved Waypoint: None", tag="waypoint_text", color=(180, 220, 255))
                with gui.group(horizontal=True):
                    gui.add_button(label="Save Checkpoint", callback=on_save_waypoint)
                    gui.add_button(label="Warp to Checkpoint", callback=on_load_waypoint)

            with gui.tab(label="Console"):
                gui.add_input_text(
                    tag="frida_log",
                    multiline=True,
                    readonly=True,
                    width=-1,
                    height=210,
                    default_value="Attached to snaptic.exe...\nDear ImACheater - Loaded Mod Menu for Snaptic Demo"
                )
                gui.add_button(label="Clear Console", callback=lambda: gui.set_value("frida_log", ""))

    gui.create_viewport(title="Dear ImACheater", width=450, height=410, always_on_top=True)
    gui.setup_dearpygui()
    gui.show_viewport()
    gui.set_primary_window("main_window", True)
    gui.start_dearpygui()

    gui.destroy_context()
    session.detach()

except Exception:
    traceback.print_exc()
    input("\nError occurred! Press Enter to close...")
