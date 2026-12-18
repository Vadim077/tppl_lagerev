from dataclasses import dataclass
import math


@dataclass
class Led:
    """Состояние одного светодиода"""

    is_on: bool = False
    color: str = "#000000"
    brightness: int = 100

    def effective_hex(self) -> str:
        """Считает итоговый hex-цвет с яркостью"""
        if not self.is_on:
            return "000000"

        r = int(self.color[1:3], 16)
        g = int(self.color[3:5], 16)
        b = int(self.color[5:7], 16)

        # Округление вверх по формуле яркости
        r = min(255, math.ceil(r * self.brightness / 100))
        g = min(255, math.ceil(g * self.brightness / 100))
        b = min(255, math.ceil(b * self.brightness / 100))
        return f"{r:02X}{g:02X}{b:02X}"

    def format_state(self, index: int) -> str:
        """Строка состояния для трассы"""
        state = "on" if self.is_on else "off"
        return f"LED {index} {state}, color {self.color}, brightness {self.brightness}%"
