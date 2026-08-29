"""
Configuration for the EPI monitoring camera client.
Edit the values below before deploying to the Raspberry Pi.
"""

# --- Wi-Fi settings ---
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# --- Device identity ---
# Unique id for this camera. Used in the S3 file name so multiple
DEVICE_ID = "rpi01"

# --- AWS settings ---
AWS_REGION = "sa-east-1"
S3_BUCKET = "perceptra-epis-1"
S3_PREFIX = "raw/"  # the only prefix the inference service listens to

# --- Capture settings ---
CAPTURE_INTERVAL_SECONDS = 2  # ~30 frames/minute, matches the pipeline's expected rate
LOCAL_TMP_DIR = "/home/pi/epi_camera_tmp"  # local buffer, cleared after each upload

# NOTE: AWS credentials are NOT set here on purpose.
# They must come from the "hardware-rpi01" IAM user (PutObject-only on raw/*)
# configured via `aws configure` or environment variables, so boto3 picks
# them up automatically. See README.md.
