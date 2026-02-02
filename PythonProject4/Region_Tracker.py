import time
import threading
import requests
import socket
from datetime import datetime
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as item

# Configuration
UPDATE_INTERVAL = 5
# Using a more robust speed test URL for different regions
SPEED_TEST_URL = "http://cachefly.cachefly.net/10mb.test"
PING_HOST = "8.8.8.8"


class VPNTracker:
    def __init__(self):
        self.country_name = "Detecting..."
        self.country_code = "UN"
        self.start_time = datetime.now()
        self.current_session_ip = None
        self.speed_result = "Click to test"
        self.ping_result = "Calculating..."
        self.is_running = True
        self.icon = None

    def get_ping(self):
        """Measure ping (latency) using socket connection."""
        try:
            start = time.time()
            sock = socket.create_connection((PING_HOST, 53), timeout=2)
            ping = (time.time() - start) * 1000
            sock.close()
            self.ping_result = f"{int(ping)} ms"
        except Exception:
            self.ping_result = "Error"

    def get_location_data(self):
        """Fetch IP info and update connection timer."""
        try:
            response = requests.get("http://ip-api.com/json/", timeout=4).json()
            new_ip = response.get("query")

            if new_ip != self.current_session_ip:
                self.start_time = datetime.now()
                self.current_session_ip = new_ip

            self.country_name = response.get("country", "Unknown")
            self.country_code = response.get("countryCode", "UN")
        except Exception:
            self.country_name = "Network Error"
            self.country_code = "ER"

    def run_speed_test(self):
        """Measure download speed with a more reliable source."""
        self.speed_result = "Testing..."
        try:
            start_time = time.time()
            response = requests.get(SPEED_TEST_URL, stream=True, timeout=20)
            content_size = 0
            for chunk in response.iter_content(chunk_size=16384):
                content_size += len(chunk)
                if time.time() - start_time > 15:  # Timeout safety
                    break

            duration = time.time() - start_time
            mbps = (content_size * 8) / (duration * 1024 * 1024)
            self.speed_result = f"{mbps:.2f} Mbps"
        except Exception:
            self.speed_result = "Failed"

    def draw_flag_icon(self, code):
        """Draw simplified flags including Lithuania and England."""
        img = Image.new('RGB', (64, 64), color='black')
        draw = ImageDraw.Draw(img)

        if code == 'RU':
            draw.rectangle([0, 0, 64, 21], fill="white")
            draw.rectangle([0, 21, 64, 42], fill="blue")
            draw.rectangle([0, 42, 64, 64], fill="red")
        elif code == 'NL':
            draw.rectangle([0, 0, 64, 21], fill="#AE1C28")
            draw.rectangle([0, 21, 64, 42], fill="white")
            draw.rectangle([0, 42, 64, 64], fill="#21468B")
        elif code == 'DE':
            draw.rectangle([0, 0, 64, 21], fill="black")
            draw.rectangle([0, 21, 64, 42], fill="#FF0000")
            draw.rectangle([0, 42, 64, 64], fill="#FFCC00")
        elif code == 'SE':
            draw.rectangle([0, 0, 64, 64], fill="#006AA7")
            draw.rectangle([20, 0, 32, 64], fill="#FECC00")
            draw.rectangle([0, 25, 64, 37], fill="#FECC00")
        elif code == 'LT':  # Lithuania
            draw.rectangle([0, 0, 64, 21], fill="#FDB913")  # Yellow
            draw.rectangle([0, 21, 64, 42], fill="#006A44")  # Green
            draw.rectangle([0, 42, 64, 64], fill="#C1272D")  # Red
        elif code == 'GB':  # England / UK
            draw.rectangle([0, 0, 64, 64], fill="white")
            draw.rectangle([26, 0, 38, 64], fill="#CE1126")  # Vertical
            draw.rectangle([0, 26, 64, 38], fill="#CE1126")  # Horizontal
        else:
            draw.rectangle([0, 0, 64, 64], fill="gray")
            draw.text((10, 25), code, fill="white")

        return img

    def format_uptime(self):
        delta = datetime.now() - self.start_time
        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        mins, secs = divmod(remainder, 60)
        return f"{hours:02d}:{mins:02d}:{secs:02d}"

    def create_menu(self):
        """Create menu with updated data and clickable placeholders."""
        return pystray.Menu(
            item(f"Country: {self.country_name}", lambda: None),
            item(f"Uptime: {self.format_uptime()}", lambda: None),
            item(f"Ping: {self.ping_result}", lambda: None),
            item(f"Speed: {self.speed_result}", lambda: None),
            pystray.Menu.SEPARATOR,
            item("Check Speed Now", self.on_speed_click),
            item("Exit", self.on_exit_click)
        )

    def on_speed_click(self, icon):
        threading.Thread(target=self.run_speed_test, daemon=True).start()

    def on_exit_click(self, icon):
        self.is_running = False
        icon.stop()

    def update_cycle(self, icon):
        while self.is_running:
            self.get_location_data()
            self.get_ping()
            icon.icon = self.draw_flag_icon(self.country_code)
            icon.menu = self.create_menu()
            time.sleep(UPDATE_INTERVAL)

    def run(self):
        initial_img = self.draw_flag_icon("UN")
        self.icon = pystray.Icon("vpn_monitor", initial_img, "VPN Monitor")
        self.icon.menu = self.create_menu()

        thread = threading.Thread(target=self.update_cycle, args=(self.icon,), daemon=True)
        thread.start()
        self.icon.run()


if __name__ == "__main__":
    app = VPNTracker()
    app.run()