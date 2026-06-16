import os
import ctypes
from datetime import datetime
from PIL import ImageGrab
from typing import Any

from tools.registry import BaseTool

class SystemTool(BaseTool):
    """
    Controls system-level functions like screenshots and media keys.
    """
    
    @property
    def name(self) -> str:
        return "system_control"

    @property
    def description(self) -> str:
        return "Control system volume or take screenshots."

    async def execute(self, params: dict[str, Any]) -> str:
        action = params.get("action", "").lower()

        if action == "screenshot":
            desktop = os.path.join(os.environ["USERPROFILE"], "Desktop")
            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            path = os.path.join(desktop, filename)
            try:
                ImageGrab.grab().save(path)
                return f"Screenshot saved to Desktop as {filename}"
            except Exception as e:
                return f"Failed to take screenshot: {e}"

        elif action == "mute":
            # VK_VOLUME_MUTE = 0xAD
            ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0xAD, 0, 2, 0)
            return "Toggled system mute."
            
        elif action == "volume_up":
            # VK_VOLUME_UP = 0xAF
            for _ in range(5):
                ctypes.windll.user32.keybd_event(0xAF, 0, 0, 0)
                ctypes.windll.user32.keybd_event(0xAF, 0, 2, 0)
            return "Increased system volume."
            
        elif action == "volume_down":
            # VK_VOLUME_DOWN = 0xAE
            for _ in range(5):
                ctypes.windll.user32.keybd_event(0xAE, 0, 0, 0)
                ctypes.windll.user32.keybd_event(0xAE, 0, 2, 0)
            return "Decreased system volume."

        return f"Unknown system action: {action}"
