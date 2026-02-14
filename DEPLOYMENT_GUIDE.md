# Deployment Guide & Apps SDK Submission Checklist

## Pre-Deployment Checklist

### 1. Code Quality
- [x] All tests passing (`pytest`)
- [x] Type hints for all functions
- [x] Error handling implemented
- [x] Input validation with Pydantic
- [x] Logging configured
- [ ] Code review completed
- [ ] Security audit performed

### 2. Configuration
- [ ] Production `.env` file created (DO NOT commit)
- [ ] `MOCK_MODE=false` for production
- [ ] Valid `CORE_API_BASE_URL` configured
- [ ] Valid `CORE_API_KEY` obtained
- [ ] HTTPS enabled
- [ ] CORS origins restricted to production domains
- [ ] Rate limiting configured

### 3. Security
- [ ] API keys stored securely (not in code)
- [ ] HTTPS/TLS certificate configured
- [ ] Input validation tested with edge cases
- [ ] SQL injection prevention (if using DB)
- [ ] XSS prevention in outputs
- [ ] Rate limiting per IP/user
- [ ] Authentication for admin endpoints (if any)
- [ ] Secrets rotation plan documented

### 4. Infrastructure
- [ ] Server provisioned (AWS/GCP/Azure/etc.)
- [ ] Domain name configured
- [ ] DNS records set up
- [ ] SSL certificate installed
- [ ] Firewall rules configured
- [ ] Load balancer set up (if needed)
- [ ] Auto-scaling configured (if needed)

### 5. Monitoring & Logging
- [ ] Log aggregation service configured (e.g., CloudWatch, Datadog)
- [ ] Error tracking set up (e.g., Sentry)
- [ ] Uptime monitoring configured
- [ ] Performance metrics tracked
- [ ] Alerts configured for errors/downtime
- [ ] Request tracking with IDs working

### 6. Documentation
- [x] README.md complete
- [x] API documentation included
- [x] Tool schemas documented
- [x] Configuration variables documented
- [ ] Deployment guide written (this file)
- [ ] Troubleshooting guide complete
- [ ] Architecture diagram created

## Deployment Steps

### Option 1: Direct Server Deployment

1. **Provision server:**
   ```bash
   # Ubuntu/Debian example
   sudo apt update
   sudo apt install python3.11 python3-pip nginx certbot
   ```

2. **Clone repository:**
   ```bash
   cd /opt
   sudo git clone <your-repo> toolchecker-mcp
   cd toolchecker-mcp
   ```

3. **Set up Python environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   sudo nano .env
   # Set production values
   MOCK_MODE=false
   CORE_API_BASE_URL=https://api.toolchecker.com
   CORE_API_KEY=<your-production-key>
   HOST=127.0.0.1
   PORT=8000
   LOG_LEVEL=INFO
   ```

5. **Set up systemd service:**
   ```bash
   sudo nano /etc/systemd/system/toolchecker-mcp.service
   ```

   ```ini
   [Unit]
   Description=ToolChecker MCP Server
   After=network.target

   [Service]
   Type=notify
   User=www-data
   Group=www-data
   WorkingDirectory=/opt/toolchecker-mcp
   Environment="PATH=/opt/toolchecker-mcp/venv/bin"
   ExecStart=/opt/toolchecker-mcp/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable toolchecker-mcp
   sudo systemctl start toolchecker-mcp
   sudo systemctl status toolchecker-mcp
   ```

6. **Configure Nginx reverse proxy:**
   ```bash
   sudo nano /etc/nginx/sites-available/toolchecker-mcp
   ```

   ```nginx
   server {
       listen 80;
       server_name mcp.yourdomain.com;

       location / {
           return 301 https://$server_name$request_uri;
       }
   }

   server {
       listen 443 ssl http2;
       server_name mcp.yourdomain.com;

       ssl_certificate /etc/letsencrypt/live/mcp.yourdomain.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/mcp.yourdomain.com/privkey.pem;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

   ```bash
   sudo ln -s /etc/nginx/sites-available/toolchecker-mcp /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl reload nginx
   ```

7. **Obtain SSL certificate:**
   ```bash
   sudo certbot --nginx -d mcp.yourdomain.com
   ```

8. **Test deployment:**
   ```bash
   curl https://mcp.yourdomain.com/health
   ```

### Option 2: Docker Deployment

1. **Create Dockerfile** (see README.md)

2. **Build image:**
   ```bash
   docker build -t toolchecker-mcp:latest .
   ```

3. **Run container:**
   ```bash
   docker run -d \
     --name toolchecker-mcp \
     -p 8000:8000 \
     --env-file .env.production \
     --restart unless-stopped \
     toolchecker-mcp:latest
   ```

4. **Configure reverse proxy** (same as Option 1, step 6)

### Option 3: Cloud Platform Deployment

#### AWS (Elastic Beanstalk)

1. Install EB CLI: `pip install awsebcli`
2. Initialize: `eb init -p python-3.11 toolchecker-mcp`
3. Create environment: `eb create toolchecker-mcp-prod`
4. Set environment variables: `eb setenv MOCK_MODE=false CORE_API_KEY=xxx`
5. Deploy: `eb deploy`

#### Google Cloud (Cloud Run)

1. Build container: `gcloud builds submit --tag gcr.io/PROJECT-ID/toolchecker-mcp`
2. Deploy: `gcloud run deploy toolchecker-mcp --image gcr.io/PROJECT-ID/toolchecker-mcp --platform managed`
3. Set env vars in Cloud Console

#### Heroku

1. Create app: `heroku create toolchecker-mcp`
2. Set env vars: `heroku config:set MOCK_MODE=false CORE_API_KEY=xxx`
3. Deploy: `git push heroku main`

## Apps SDK Submission Checklist

### OpenAI ChatGPT Apps/Developer Mode

1. **Prepare MCP Server URL:**
   - Production URL: `https://mcp.yourdomain.com/mcp`
   - Must be HTTPS
   - Must be publicly accessible

2. **Tool Definitions:**

   Create JSON schema for each tool (for submission):

   **tc_extract:**
   ```json
   {
     "name": "tc_extract",
     "description": "Extract comparison requirements from natural language query for AI tool comparison",
     "parameters": {
       "type": "object",
       "properties": {
         "query": {
           "type": "string",
           "description": "Natural language query describing tools to compare"
         },
         "context": {
           "type": "object",
           "description": "Additional context for comparison"
         }
       },
       "required": ["query"]
     }
   }
   ```

   **tc_sources:**
   ```json
   {
     "name": "tc_sources",
     "description": "Gather relevant sources for tool comparison based on comparison spec",
     "parameters": {
       "type": "object",
       "properties": {
         "comparison_spec": {
           "type": "object",
           "description": "Comparison specification from tc_extract"
         },
         "source_policy": {
           "type": "string",
           "enum": ["official_first", "balanced"],
           "description": "Source gathering strategy"
         }
       },
       "required": ["comparison_spec"]
     }
   }
   ```

   **tc_report:**
   ```json
   {
     "name": "tc_report",
     "description": "Generate comprehensive comparison report in Notion-friendly markdown",
     "parameters": {
       "type": "object",
       "properties": {
         "comparison_spec": {
           "type": "object",
           "description": "Comparison specification"
         },
         "sources": {
           "type": "array",
           "description": "Sources gathered from tc_sources"
         },
         "report_style": {
           "type": "string",
           "description": "Report style format"
         }
       },
       "required": ["comparison_spec", "sources"]
     }
   }
   ```

3. **Testing Requirements:**
   - [ ] All tools tested with valid inputs
   - [ ] Error handling tested
   - [ ] Rate limiting tested
   - [ ] Timeout handling tested
   - [ ] Large payload handling tested

4. **Documentation for Submission:**
   - [ ] Tool descriptions clear and concise
   - [ ] Parameter descriptions complete
   - [ ] Example requests provided
   - [ ] Expected responses documented
   - [ ] Error codes documented

5. **Privacy & Security Documentation:**
   - [ ] Data retention policy documented
   - [ ] Privacy policy available
   - [ ] Terms of service available
   - [ ] GDPR compliance (if applicable)
   - [ ] Data processing agreement

6. **Support Information:**
   - [ ] Support email configured
   - [ ] Documentation URL provided
   - [ ] Status page URL (optional)

### Submission Process

1. **Register MCP Server:**
   - Go to ChatGPT Developer Console
   - Add new MCP integration
   - Provide server URL: `https://mcp.yourdomain.com/mcp`
   - Submit tool definitions

2. **Verification:**
   - OpenAI will test your endpoints
   - Ensure server is responding correctly
   - Monitor logs during verification

3. **Approval & Go Live:**
   - Address any feedback from review
   - Once approved, server will be available in ChatGPT

## Post-Deployment Monitoring

### Daily Checks
- [ ] Check error rates in logs
- [ ] Verify uptime (should be >99.9%)
- [ ] Review performance metrics
- [ ] Check Core API connectivity

### Weekly Maintenance
- [ ] Review and rotate logs
- [ ] Update dependencies (security patches)
- [ ] Review cost/usage metrics
- [ ] Check SSL certificate expiration

### Monthly Reviews
- [ ] Performance optimization
- [ ] User feedback review
- [ ] Capacity planning
- [ ] Security audit

## Rollback Plan

If deployment issues occur:

1. **Immediate Rollback:**
   ```bash
   # Systemd
   sudo systemctl stop toolchecker-mcp
   # Restore previous version
   cd /opt/toolchecker-mcp
   git checkout <previous-commit>
   sudo systemctl start toolchecker-mcp
   ```

2. **Docker Rollback:**
   ```bash
   docker stop toolchecker-mcp
   docker rm toolchecker-mcp
   docker run -d --name toolchecker-mcp toolchecker-mcp:previous-tag
   ```

3. **Notify stakeholders** about the rollback

4. **Investigate root cause** in logs

5. **Fix and redeploy** when ready

## Performance Optimization

### Recommended Settings

- **Workers:** 2 × CPU cores
- **Worker class:** uvicorn.workers.UvicornWorker
- **Timeout:** 60s
- **Keep-alive:** 5s
- **Max requests per worker:** 1000 (to prevent memory leaks)

### Caching Strategy

Consider adding caching for:
- Frequently requested comparison specs
- Popular tool combinations
- Common source queries

Use Redis or in-memory cache with appropriate TTL.

## Cost Estimation

### Infrastructure Costs (Monthly)

- **Small (< 1000 req/day):** $10-30
  - 1 vCPU, 1GB RAM
  - Shared hosting or basic VPS

- **Medium (< 10k req/day):** $50-100
  - 2 vCPU, 4GB RAM
  - Managed platform or dedicated VPS

- **Large (< 100k req/day):** $200-500
  - 4+ vCPU, 8GB+ RAM
  - Load balancer, auto-scaling
  - Enhanced monitoring

### Additional Costs
- Domain name: $10-20/year
- SSL certificate: Free (Let's Encrypt) or $50-200/year
- Monitoring tools: $0-50/month
- Log aggregation: $0-100/month

## Next Steps

1. [ ] Complete all pre-deployment checklist items
2. [ ] Choose deployment option and execute
3. [ ] Verify deployment with test requests
4. [ ] Set up monitoring and alerting
5. [ ] Complete Apps SDK submission
6. [ ] Monitor for first 48 hours closely
7. [ ] Document any issues and solutions
8. [ ] Plan for scaling if needed

## Contact & Support

- Technical Lead: [Your Name]
- Email: [support@yourdomain.com]
- Emergency Escalation: [Phone/Slack]
- Documentation: https://mcp.yourdomain.com/docs

---

**Last Updated:** 2026-01-17
**Version:** 1.0
