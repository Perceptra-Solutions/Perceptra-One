"""
EPI Monitoring - Camera Client for Raspberry Pi
=================================================
Connects to Wi-Fi, then continuously captures photos and uploads them
to the S3 bucket used by the EPI / structural crack inference pipeline.

The hardware's only job is to upload to raw/.
Everything else (inference, alerts, web display) happens downstream.
"""

import os
import time
import logging
import subprocess

import boto3
from picamera2 import Picamera2

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("epi_camera")


class WiFiConnector:
    """Connects the Raspberry Pi to a Wi-Fi network using nmcli."""

    def __init__(self, ssid, password):
        self.ssid = ssid
        self.password = password

class WiFiConnector:
    """Connects the Raspberry Pi to a Wi-Fi network using nmcli."""

    def __init__(self, ssid, password):
        self.ssid = ssid
        self.password = password

    def is_connected(self):
        result = subprocess.run(["nmcli", "-t", "-f", "ACTIVE,SSID", "device", "wifi"],
                                capture_output=True, text=True)
        return f"yes:{self.ssid}" in result.stdout

    def connect(self, retries=10):
        for attempt in range(retries):
            if self.is_connected():
                logger.info("Connected to '%s'.", self.ssid)
                return

            logger.info("Connecting to '%s' (attempt %d)...", self.ssid, attempt + 1)
            result = subprocess.run(
                ["nmcli", "device", "wifi", "connect", self.ssid, "password", self.password],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                logger.info("Connected to '%s'.", self.ssid)
                return

            logger.warning("Attempt failed: %s", result.stderr.strip())
            time.sleep(5)

        raise RuntimeError(f"Could not connect to '{self.ssid}'")


class CameraCapture:
    """Wraps the Raspberry Pi camera to take still photos as .jpg files."""

    def __init__(self, output_dir):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

        self.camera = Picamera2()
        self.camera.configure(self.camera.create_still_configuration())
        self.camera.start()
        time.sleep(2)  # let the sensor warm up before the first capture

    def take_photo(self, filename):
        filepath = os.path.join(self.output_dir, filename)
        self.camera.capture_file(filepath)
        return filepath

    def stop(self):
        self.camera.stop()


class S3Uploader:
    """Uploads photos to the raw/ prefix of the EPI monitoring bucket."""

    def __init__(self, bucket, region, prefix):
        self.bucket = bucket
        self.prefix = prefix
        self.client = boto3.client("s3", region_name=region)

    def upload(self, local_filepath, filename):
        key = f"{self.prefix}{filename}"
        self.client.upload_file(local_filepath, self.bucket, key)
        logger.info("Uploaded to s3://%s/%s", self.bucket, key)
        return key


class EpiCameraService:
    """Main loop: capture a photo, upload it, remove the local copy, repeat."""

    def __init__(self, device_id, interval, camera, uploader):
        self.device_id = device_id
        self.interval = interval
        self.camera = camera
        self.uploader = uploader

    def _build_filename(self):
        # raw/<device_id>_<timestamp_ms>.jpg
        timestamp_ms = int(time.time() * 1000)
        return f"{self.device_id}_{timestamp_ms}.jpg"

    def run_forever(self):
        logger.info("Starting capture loop (every %ss)...", self.interval)
        while True:
            filename = self._build_filename()
            filepath = None
            try:
                filepath = self.camera.take_photo(filename)
                self.uploader.upload(filepath, filename)
            except Exception as error:
                logger.error("Error during capture/upload cycle: %s", error)
            finally:
                # raw/ is meant to be a transit buffer, not permanent storage,
                # so the local copy is removed right after the upload attempt.
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
            time.sleep(self.interval)


def main():
    wifi = WiFiConnector(config.WIFI_SSID, config.WIFI_PASSWORD)
    wifi.connect()

    camera = CameraCapture(config.LOCAL_TMP_DIR)
    uploader = S3Uploader(config.S3_BUCKET, config.AWS_REGION, config.S3_PREFIX)
    service = EpiCameraService(config.DEVICE_ID, config.CAPTURE_INTERVAL_SECONDS, camera, uploader)

    try:
        service.run_forever()
    except KeyboardInterrupt:
        logger.info("Stopping service...")
    finally:
        camera.stop()


if __name__ == "__main__":
    main()
