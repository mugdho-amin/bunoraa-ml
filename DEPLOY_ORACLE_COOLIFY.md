# Deploy bunoraa-ml on Oracle Cloud Always Free + Coolify

## Architecture

```
                          Cloudflare (DNS + Tunnel)
                               │
                     ┌─────────┴──────────┐
                     │                    │
               bunoraa.com           ml.bunoraa.com
               (Vercel)                 │
                                   Cloudflare Tunnel
                                   (outbound-only)
                                        │
                              Oracle ARM VM (24GB RAM)
                              ├─ Coolify (PaaS dashboard)
                              ├─ bunoraa-ml (Docker)
                              ├─ Redis (one-click via Coolify)
                              └─ Persistent volumes
                                   ├─ /app/registry (ML models)
                                   └─ /app/models_data (model data)
                                        │
                                   Upstash Redis (external)
                                   Production PostgreSQL (external)
```

**Cost: $0/month** (Oracle Always Free: 4 ARM cores, 24 GB RAM, 200 GB disk, 10 TB bandwidth)

---

## Prerequisites

- [Oracle Cloud account](https://cloud.oracle.com) (free tier, needs credit card for verification but never charges)
- Domain managed by Cloudflare (you already have bunoraa.com)
- SSH key pair (`ssh-keygen -t ed25519 -f ~/.ssh/oracle`)

---

## Step 1: Provision the Oracle ARM VM

### 1.1 Create the instance

1. Go to **Oracle Cloud Console → Compute → Instances → Create Instance**
2. Set these values:

   | Setting | Value |
   |---|---|
   | Name | `bunoraa-ml` |
   | Image | **Canonical Ubuntu 24.04 Minimal aarch64** |
   | Shape | **VM.Standard.A1.Flex** (Ampere ARM) |
   | OCPUs | **4** |
   | Memory | **24 GB** |
   | Boot volume | **200 GB** (use full free storage quota) |
   | SSH key | Upload your public key |

3. Click **Create**

> **Out of capacity?** Try a different availability domain, retry at off-peak hours, or start with 2 OCPU / 12 GB and resize later. Mumbai, Hyderabad, Singapore, and Tokyo regions tend to have capacity.

### 1.2 Open firewall ports

**OCI Network Security List** (the gotcha that wastes hours):

1. Go to **Networking → Virtual Cloud Networks → your VCN → Security Lists → Default Security List**
2. Add these **Ingress Rules**:

   | Source Type | Source | Protocol | Destination Port |
   |---|---|---|---|
   | CIDR | `0.0.0.0/0` | TCP | `22` (SSH) |
   | CIDR | `0.0.0.0/0` | TCP | `80` (HTTP) |
   | CIDR | `0.0.0.0/0` | TCP | `443` (HTTPS) |
   | CIDR | `0.0.0.0/0` | TCP | `8000` (Coolify dashboard) |

   > **Note:** If using Cloudflare Tunnel (recommended), you only need port 22 open. The tunnel is outbound-only. But keep 80/443 open initially for Let's Encrypt SSL provisioning during Coolify setup.

---

## Step 2: Harden the VM

SSH into your new VM:
```bash
ssh -i ~/.ssh/oracle ubuntu@<your-vm-public-ip>
```

### 2.1 System updates & firewall
```bash
sudo apt update && sudo apt upgrade -y

# Open ports at OS level (Oracle's iptables is restrictive by default)
sudo iptables -I INPUT 6 -p tcp --dport 22 -j ACCEPT
sudo iptables -I INPUT 6 -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -p tcp --dport 443 -j ACCEPT
sudo iptables -I INPUT 6 -p tcp --dport 8000 -j ACCEPT
sudo netfilter-persistent save

# Install fail2ban
sudo apt install fail2ban -y
sudo systemctl enable fail2ban
```

### 2.2 Disable root SSH, use key-only auth
```bash
sudo sed -i 's/^PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
sudo sed -i 's/^#PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
sudo sed -i 's/^PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
sudo systemctl restart sshd
```

### 2.3 Set up automatic security updates
```bash
sudo apt install unattended-upgrades -y
sudo dpkg-reconfigure --priority=low unattended-upgrades
# Select "Yes" when prompted
```

---

## Step 3: Install Coolify

```bash
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | sudo bash
```

The installer:
- Installs Docker Engine 24+
- Pulls Coolify containers
- Starts the stack

**IMPORTANT:** The installer prints a URL like `http://<ip>:8000`. Open it **immediately** in your browser and create the admin account. The first-time registration is unauthenticated — whoever completes it first owns the dashboard.

### If you use Cloudflare Tunnel (recommended)

Skip opening port 8000 to the public. Instead:

1. Create a tunnel in Cloudflare Dashboard → Networks → Tunnels
2. Install cloudflared:
   ```bash
   curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64 -o cloudflared
   sudo mv cloudflared /usr/local/bin/
   sudo chmod +x /usr/local/bin/cloudflared
   sudo cloudflared service install <your-tunnel-token>
   ```
3. Add a public hostname: `coolify.bunoraa.com` → `http://localhost:8000`
4. Access Coolify at `https://coolify.bunoraa.com`

---

## Step 4: Configure Coolify

### 4.1 Add your server

1. In Coolify dashboard, go to **Servers → Add**
2. Connect via SSH to your Oracle VM (use the local IP or `host.docker.internal` if connecting from within Docker)
3. Coolify installs its agent automatically

### 4.2 Add a project

1. Go to **Projects → New**
2. Name it `bunoraa`

### 4.3 Add environment variables as a shared resource

Go to **Projects → bunoraa → Environments → Production → Environment Variables** and add:

```env
ENVIRONMENT=production
REDIS_URL=rediss://default:pass@us1-your-instance.upstash.io:6379
DATABASE_URL=postgresql://user:pass@your-db-host:5432/bunoraa_db
SENTRY_DSN=https://key@o000.ingest.us.sentry.io/project
CORS_ALLOWED_ORIGINS=https://bunoraa.com,https://www.bunoraa.com,https://admin.bunoraa.com
ALLOWED_HOSTS=localhost,127.0.0.1,ml.bunoraa.com
OPENAPI_ENABLED=false
START_GRPC_IN_API=true
```

---

## Step 5: Deploy bunoraa-ml

### 5.1 Via Dockerfile (recommended)

1. In Coolify, go to **Applications → New**
2. Source: **Private Repository → GitHub App**
3. Connect your GitHub repo (e.g., `your-org/bunoraa`)
4. Set:
   - **Build Pack:** Dockerfile
   - **Base Directory:** `bunoraa-ml`
   - **Port:** `7860`
5. **Environment Variables:** Copy from the shared env (Step 4.3)
6. **Persistent Storage:**
   - `/app/registry` → `ml-registry`
   - `/app/models_data` → `ml-models-data`
7. **Domain:** `ml.bunoraa.com`
8. Click **Deploy**

### 5.2 Via pre-built Docker image (alternative)

If you build images in CI:

```bash
docker build -t ghcr.io/your-org/bunoraa-ml:latest .
docker push ghcr.io/your-org/bunoraa-ml:latest
```

Then in Coolify: **Applications → New → Docker Image**, enter `ghcr.io/your-org/bunoraa-ml:latest`.

### 5.3 Add Redis (optional, only if not using Upstash)

In Coolify, go to **Databases → New → Redis**. Coolify provisions a Redis container with persistent storage.

---

## Step 6: Set up Cloudflare Tunnel for ML service

### 6.1 Create tunnel routes

In your Cloudflare Tunnel config, add:

```
ingress:
  - hostname: ml.bunoraa.com
    service: http://localhost:7860
  - hostname: coolify.bunoraa.com
    service: http://localhost:8000
  - hostname: "*.bunoraa.com"
    service: http://localhost:80
  - service: http_status:404
```

### 6.2 DNS

Add a CNAME record:
- **Name:** `ml`
- **Target:** `<tunnel-id>.cfargotunnel.com`
- **Proxy:** Proxied (orange cloud)

### 6.3 Verify

```bash
curl -I https://ml.bunoraa.com/health
# Expected: HTTP/1.1 200 OK
# Body: {"status": "healthy", "grpc_port": 50051}
```

---

## Step 7: Production Hardening Checklist

### Security
- [ ] Root SSH login disabled
- [ ] Password authentication disabled
- [ ] fail2ban running with SSH jail
- [ ] unattended-upgrades configured
- [ ] UFW or iptables restricts all ports except 22, 80, 443, 8000
- [ ] Cloudflare Tunnel deployed — zero public ports exposed
- [ ] All secrets stored in Coolify env vars, never in code
- [ ] Oracle boot volume encrypted (enabled by default)

### Reliability
- [ ] Health check configured (30s interval)
- [ ] Container restart policy: `unless-stopped`
- [ ] Resource limits set (2 CPU, 4 GB RAM max)
- [ ] Persistent volumes for model registry and data
- [ ] `docker system prune` on weekly cron
  ```bash
  # Add to crontab:
  0 3 * * 0 docker system prune -af --filter "until=72h" >> /var/log/docker-prune.log 2>&1
  ```

### Oracle Idle Prevention
Oracle reclaims instances with <20% CPU/network/memory for 7 consecutive days.

**Solution:** Add a cron job that generates minimal activity every 6 hours:

```bash
# Install stress tool
sudo apt install stress -y

# Add to crontab (runs every 6 hours)
echo "0 */6 * * * /usr/bin/stress -c 1 -t 30 >> /dev/null 2>&1" | sudo tee -a /var/spool/cron/crontabs/ubuntu
```

Or use the provided `oracle-keepalive.sh` script:
```bash
chmod +x oracle-keepalive.sh
(crontab -l 2>/dev/null; echo "0 */6 * * * /home/ubuntu/oracle-keepalive.sh") | crontab -
```

### Monitoring
- [ ] Coolify sends build/deploy notifications (Discord/Telegram/Email)
- [ ] Sentry configured for error tracking
- [ ] Health endpoint returns `200 OK`
- [ ] Uptime monitor on `https://ml.bunoraa.com/health` (e.g., UptimeRobot free tier)

---

## Updating the ML Service

Push to your GitHub repo's main branch → Coolify auto-deploys:

```
git push origin main
# Coolify detects the push, rebuilds the Docker image, redeploys with zero-downtime
```

To manually redeploy: Coolify dashboard → Application → Deploy.

---

## Troubleshooting

### Container keeps restarting
```bash
# Check Coolify logs for the app
# Or SSH and check Docker directly:
docker ps -a --filter name=bunoraa-ml
docker logs <container-id>
```

### Out of host capacity on Oracle
- Switch availability domain
- Try a smaller shape (2 OCPU / 12 GB) then resize
- Retry at different hours (capacity frees in bursts)
- Consider upgrading to Pay-As-You-Go (still free within Always Free limits, but gets priority)

### Cloudflare Tunnel gives 502 Bad Gateway
- The tunnel container can't reach your service via `localhost` — use the Docker bridge gateway `10.0.2.1` instead:
  ```
  service: http://10.0.2.1:7860
  ```

### ARM compatibility: faiss-cpu
`faiss-cpu` v1.13.2+ has official ARM64 wheels on PyPI. If you hit issues, pin to:
```
faiss-cpu>=1.13.2,<2.0.0
```

---

## Files Reference

| File | Purpose |
|------|---------|
| `Dockerfile` | Multi-stage Docker build for ARM & x86 |
| `.dockerignore` | Prevents build context bloat |
| `coolify-docker-compose.yml` | Coolify Docker Compose deployment template |
| `.env.production` | Environment variable template |
| `oracle-keepalive.sh` | Prevents Oracle idle instance reclaim |
| `app/main.py` | FastAPI app with health endpoint |
| `supervisord.conf` | Manages FastAPI + gRPC processes |
