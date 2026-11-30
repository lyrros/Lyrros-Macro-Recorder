from os import path, system
from sys import platform

from utils.get_file import resource_path

try:
    from win10toast import ToastNotifier
except Exception:
    print("Not on windows. win10toast not imported.")


def show_notification_minim(main_app):
    if platform == "win32":
        from win10toast import ToastNotifier

        toast = ToastNotifier()
        try:
            toast.show_toast(
                title="Lyrro's Macro Recorder",
                msg=main_app.text_content["options_menu"]["settings_menu"]["minimization_toast"],
                duration=3,
                icon_path=resource_path(path.join("assets", "logo.ico"))
            )
        except:
            pass

    elif "linux" in platform.lower():
        system(f"""notify-send -u normal "Lyrro's Macro Recorder" "{main_app.text_content["options_menu"]["settings_menu"]["minimization_toast"]}" """)
    elif "darwin" in platform.lower():
        # Passed as an AppleScript argument instead of through the shell: the
        # apostrophe in the app name used to end the shell quote, so osascript
        # failed with error -2741 on every minimized record/playback.
        import subprocess
        message = str(main_app.text_content["options_menu"]["settings_menu"]["minimization_toast"])
        message = message.replace("\\", "/").replace('"', "'")
        script = 'display notification "%s" with title "Lyrro\u2019s Macro Recorder"' % message
        try:
            subprocess.run(["osascript", "-e", script], check=False, capture_output=True, timeout=5)
        except Exception:
            pass
