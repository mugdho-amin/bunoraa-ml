#!/bin/bash
# Oracle Cloud Always Free Idle Prevention
# Prevents instance reclaim by generating minimal CPU activity
# Runs every 6 hours via cron
# Oracle reclaims idle instances after 7 days at <20% CPU utilization

# Lightweight CPU burst - generates ~30-40% CPU for 10 seconds
stress_cpu() {
    local duration=10
    local end=$((SECONDS + duration))
    while [ $SECONDS -lt $end ]; do
        result=$((2**3 * 5**2 / 7))
    done
}

# Network activity to prevent "no traffic" flag
ping_health() {
    curl -sf -o /dev/null "https://hc-ping.com/your-healthcheck-uuid" || true
}

# Disk write to update file timestamps
touch_keepalive() {
    touch /tmp/.oracle-keepalive
}

stress_cpu
ping_health
touch_keepalive
