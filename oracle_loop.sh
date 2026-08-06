#!/bin/bash

SSH_KEY_PATH="$HOME/oracle_key.pub"
PUBLIC_KEY="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ++9KPcb/a2bTsebP+peyqejjm18bAkdg+GUeDRzAXE musaddikul@DESKTOP-GQ5R6MM"
COMPARTMENT_ID="ocid1.tenancy.oc1..aaaaaaaallv4qaq3v6kxjrt25bvztb2e5hynhkcmh43a4zwmra7l5yjrveka"
SUBNET_ID="ocid1.subnet.oc1.iad.aaaaaaaacwlof4kfr6szamxf2lrp47klytvdqex2scgs7khprye7dehtxkfa"
IMAGE_ID="ocid1.image.oc1.iad.aaaaaaaa3dvtpqhqrxddfkyk25jjropedhalubzmritlr2777zqj2ybtxa4a"
SHAPE="VM.Standard.A1.Flex"

AVAILABILITY_DOMAINS=("MpbE:US-ASHBURN-AD-1" "MpbE:US-ASHBURN-AD-2" "MpbE:US-ASHBURN-AD-3")
AD_INDEX=0

if [ ! -f "$SSH_KEY_PATH" ]; then
  echo "$PUBLIC_KEY" > "$SSH_KEY_PATH"
  chmod 600 "$SSH_KEY_PATH"
fi

echo "Starting Oracle Always Free capacity requester..."

while true; do
  AD="${AVAILABILITY_DOMAINS[$AD_INDEX]}"
  AD_INDEX=$(( (AD_INDEX + 1) % 3 ))

  JITTER=$((30 + RANDOM % 90))

  echo "Attempting at $AD with ${JITTER}s jitter delay at $(date)..."
  sleep "$JITTER"

  RESPONSE=$(oci compute instance launch \
    --compartment-id "$COMPARTMENT_ID" \
    --availability-domain "$AD" \
    --shape "$SHAPE" \
    --shape-config '{"ocpus": 1, "memoryInGBs": 6}' \
    --subnet-id "$SUBNET_ID" \
    --image-id "$IMAGE_ID" \
    --ssh-authorized-keys-file "$SSH_KEY_PATH" \
    --display-name "Bunoraa-ML" \
    --boot-volume-size-in-gbs 100 \
    --assign-public-ip true 2>&1)

  EXIT_CODE=$?

  if [ $EXIT_CODE -ne 0 ]; then
    echo "$RESPONSE"
    if echo "$RESPONSE" | grep -qiE "InternalError|Out of capacity|TooManyRequests|LimitExceeded|Out of host capacity"; then
      echo "Capacity bottleneck. Rotating AD..."
    elif echo "$RESPONSE" | grep -qiE "NotAuthorizedOrNotFound|404|Authorization failed"; then
      echo "======================================"
      echo "FATAL: Invalid OCIDs. Exiting."
      echo "======================================"
      break
    else
      echo "Other error. Retrying..."
    fi
  else
    echo "======================================"
    echo "SUCCESS! Instance provisioned!"
    echo "======================================"
    break
  fi
done