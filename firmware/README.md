# Hardware Client — EPI Monitoring Camera

Simple Python client for the Raspberry Pi 3 camera. It connects to Wi-Fi,
then continuously takes photos and uploads them to `raw/` in the
S3 bucket.

## Files

- `config.py` — Wi-Fi, device, and AWS settings (edit this before deploying)
- `main.py` — the client itself (`WiFiConnector`, `CameraCapture`, `S3Uploader`, `EpiCameraService`)
- `requirements.txt` — Python dependencies
- `epi-camera.service` — systemd unit to auto-start the client on boot

## 1. Requirements

- Raspberry Pi 3 with the camera module connected and enabled
- Raspberry Pi OS (Bookworm or newer, which ships NetworkManager + `picamera2` by default)
- Python 3

## 2. Install dependencies

```bash
sudo apt update
sudo apt install -y python3-picamera2 python3-boto3
```

(Using `apt` avoids the usual pip/libcamera build headaches on Raspberry Pi.
If you prefer pip: `pip install -r requirements.txt --break-system-packages`.)

## 3. Configure AWS credentials

Use the access key/secret of the IAM user (permission: `s3:PutObject` on `raw/*` only). **Never
hardcode credentials in the script** — that's the whole point of that user
being scoped so narrowly.

```bash
aws configure
# AWS Access Key ID: <key>
# AWS Secret Access Key: <secret>
# Default region name: sa-east-1
# Default output format: json
```

This writes to `~/.aws/credentials`, which `boto3` reads automatically —
no changes needed in `main.py`.

## 4. Edit config.py

Set your real Wi-Fi name/password and a unique `DEVICE_ID` if you ever add
a second camera:

```python
WIFI_SSID = "your-network-name"
WIFI_PASSWORD = "your-network-password"
DEVICE_ID = "rpi01"
```

## 5. Test manually

```bash
cd /home/pi/hardware_client
python3 main.py
```

You should see log lines for the Wi-Fi connection and each upload
(`Uploaded to s3://perceptra-epis-1/raw/rpi01_....jpg`).

## 6. Auto-start on boot (systemd)

```bash
sudo cp epi-camera.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable epi-camera.service
sudo systemctl start epi-camera.service

# check status / logs
sudo systemctl status epi-camera.service
journalctl -u epi-camera.service -f
```

## How this follows ARQUITETURA_AWS.md

- Uploads only to `raw/`, using the `<device_id>_<timestamp_ms>.jpg` naming
  convention the inference service and doc already expect.
- Captures roughly every 2 seconds (~30 frames/minute), matching the
  frequency the pipeline was tested against.
- Deletes the local copy right after each upload attempt — `raw/` (both
  locally and in S3) is meant to be a transit buffer, not storage.
- Uses only the `hardware-rpi01` IAM user's `PutObject` permission; the
  script never tries to read, list, or delete anything in the bucket.
- If this goes beyond the hackathon stage, the doc's own recommendation
  applies: swap the fixed IAM credential for a pre-signed URL flow so the
  device never holds a permanent AWS key.
