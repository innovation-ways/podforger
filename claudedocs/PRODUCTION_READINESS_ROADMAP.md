# Production Readiness Roadmap

**Version**: 1.0
**Last Updated**: 2025-12-03
**Current Status**: 65% Complete (103/159 tasks)
**Target Launch**: 4-5 weeks from now

---

## Executive Summary

This document provides a comprehensive roadmap from current state (65% complete) to production launch. It organizes all remaining tasks into clear, sequential phases with rationale for each step, enabling independent execution with a clear path to production.

**Key Metrics**:
- 56 tasks remaining to production
- 10 critical path features
- 4 external service subscriptions needed
- 3 infrastructure deployment decisions
- 1 security migration (NextAuth.js) blocking launch

---

## Table of Contents

1. [Current State Assessment](#current-state-assessment)
2. [Critical Path to Production](#critical-path-to-production)
3. [Task Organization by Phase](#task-organization-by-phase)
4. [External Services Setup](#external-services-setup)
5. [Infrastructure Deployment](#infrastructure-deployment)
6. [Security Hardening](#security-hardening)
7. [Backup & Disaster Recovery](#backup--disaster-recovery)
8. [Testing & Validation](#testing--validation)
9. [Cost Analysis](#cost-analysis)
10. [Timeline & Dependencies](#timeline--dependencies)

---

## Current State Assessment

### Phase Completion Status

| Phase | Completion | Tasks | Status |
|-------|------------|-------|--------|
| Phase 0: Foundation | 100% | 8/8 | ✅ Complete |
| Phase 1: Backend | 100% | 40/40 | ✅ Complete |
| Phase 2: Frontend | 90% | 27/30 | ⚠️ In Progress |
| Phase 3: Distribution | 53% | 8/15 | ⚠️ Blocked |
| Phase 4: Payments | 88% | 14/16 | ⚠️ Blocked |
| Phase 5: Polish | 60% | 6/10 | ⚠️ Blocked |

### Infrastructure Assets Delivered

**Backend** (227 API endpoints):
- 53 services implemented
- 67 ORM models
- 37 database migrations
- 2,665 tests passing (80%+ coverage)
- Async TTS job architecture (DD-16)
- Multi-LLM provider support
- Database-based task queue

**Frontend** (226 components):
- 36 pages implemented
- 22 API integration hooks
- shadcn/ui component library
- TanStack Query for server state
- Next.js 16 App Router
- React 19 with TypeScript

**Critical Gaps Identified**:
1. **Authentication Security** (CRITICAL): JWT in localStorage → NextAuth.js with httpOnly cookies
2. **Email Service** (BLOCKING): Brevo implemented but not subscribed
3. **Payment Integration** (BLOCKING): Stripe mocked, needs activation
4. **Deployment Infrastructure** (BLOCKING): No production environment configured
5. **Backup Strategy** (BLOCKING): No disaster recovery procedures

---

## Critical Path to Production

These 10 tasks are **blocking launch** and must be completed sequentially:

### Week 1: Foundation & Authentication

#### 1. NextAuth.js Migration (CRITICAL - 3-4 days)
**Why**: Current JWT in localStorage is XSS vulnerable. NextAuth.js with httpOnly cookies is documented standard.

**Dependencies**: None (start immediately)

**Tasks**:
- Remove custom JWT auth code from `frontend/lib/auth/`
- Implement NextAuth.js providers (credentials, Google OAuth)
- Configure httpOnly cookie sessions
- Update all auth hooks to use NextAuth.js
- Migrate user session handling
- Update authentication tests

**Success Criteria**:
- No JWT tokens in localStorage
- All auth flows use httpOnly cookies
- Google OAuth working
- All auth tests passing

**Rationale**: This is the foundation for all other security work. Cannot proceed with security audit until auth is properly implemented.

---

#### 2. Email Verification (F021 - 1-2 days)
**Why**: User accounts need email verification to prevent spam and ensure valid contact info.

**Dependencies**: Brevo subscription (can be done in parallel)

**Tasks**:
- Subscribe to Brevo ($0/month free tier initially)
- Configure SMTP credentials in backend `.env`
- Test email sending (registration, verification, password reset)
- Update frontend to show verification banner
- Add email resend functionality
- Test email deliverability

**Success Criteria**:
- Registration emails delivered within 30 seconds
- Verification links working
- Password reset flow functional
- Unverified users see banner

**Rationale**: Email verification is a standard security practice that prevents account abuse and ensures users can recover accounts.

---

### Week 2: Core Features & Infrastructure

#### 3. Rate Limiting (F022 - 2-3 days)
**Why**: Prevent API abuse, DDoS attacks, and cost overruns from malicious usage.

**Dependencies**: None (already implemented in backend, needs frontend integration)

**Tasks**:
- Test rate limiting middleware on all endpoints
- Add user-friendly rate limit error messages in frontend
- Implement exponential backoff in API client
- Add rate limit status to API responses (X-RateLimit-Remaining headers)
- Document rate limits in API docs

**Success Criteria**:
- 100 requests/minute per user enforced
- Clear error messages when limit exceeded
- Retry-After headers working
- No server crashes under rate limit scenarios

**Rationale**: Rate limiting protects against abuse and ensures fair resource allocation. Critical before public launch.

---

#### 4. Mobile Responsive Design (F024 - 3-4 days)
**Why**: 40-60% of users access web apps from mobile devices. Poor mobile UX will cause immediate user churn.

**Dependencies**: None

**Tasks**:
- Audit all pages for mobile breakpoints (320px, 375px, 768px, 1024px)
- Fix navigation menu for mobile (hamburger menu)
- Optimize audio player for mobile (touch gestures)
- Test forms on mobile devices (keyboard behavior)
- Fix table overflow on small screens
- Test on iOS Safari and Chrome Android

**Success Criteria**:
- All pages usable on 375px width
- No horizontal scrolling
- Touch targets ≥44px
- Navigation menu accessible
- Audio player functional on mobile

**Rationale**: Mobile responsiveness is a baseline expectation. Launching without it will create negative first impressions.

---

#### 5. Stripe Integration Testing (F047 - 2-3 days)
**Why**: Payment processing is currently mocked. Need real payment flow before charging users.

**Dependencies**: Stripe account activation

**Tasks**:
- Register Stripe account (test mode first)
- Replace mocked Stripe client with real API keys
- Test payment flow end-to-end in test mode
- Implement webhook handling for payment events
- Test subscription creation and cancellation
- Test payment failure scenarios
- Configure production API keys (don't activate billing yet)

**Success Criteria**:
- Test payments working with Stripe test cards
- Webhooks receiving payment events
- Subscription lifecycle working
- Payment failures handled gracefully
- Production keys configured (inactive)

**Rationale**: Payment processing is complex and error-prone. Must be thoroughly tested in test mode before activating production billing.

---

### Week 3: Infrastructure Deployment

#### 6. Domain & DNS Setup (1 day)
**Why**: Need a production domain for frontend deployment and email addresses.

**Dependencies**: None (can be done in parallel with other tasks)

**Tasks**:
- Register `podforger.com` via Cloudflare ($10/year)
- Configure DNS records (A, AAAA, CNAME)
- Setup email routing for info@podforger.com and support@podforger.com
- Configure SPF/DKIM/DMARC for email deliverability
- Test email routing

**Success Criteria**:
- Domain resolves to production IP
- Email addresses receiving mail
- SPF/DKIM records passing validation

**Rationale**: Domain and email setup are prerequisites for Vercel deployment and customer communication.

---

#### 7. Hetzner VPS Deployment (F025 - 2-3 days)
**Why**: Need production environment for backend API and database.

**Dependencies**: Domain setup (for SSL certificates)

**Tasks**:
- Provision Hetzner CX31 VPS ($14/month)
- Install Docker + Docker Compose
- Configure Nginx reverse proxy with SSL (Let's Encrypt)
- Setup PostgreSQL with persistent volumes
- Deploy backend containers
- Configure Tailscale VPN for TTS communication
- Setup firewall rules (ports 22/80/443 only)
- Configure SSH key-only access
- Install Fail2ban for brute force protection

**Success Criteria**:
- Backend API accessible at api.podforger.com
- HTTPS working with valid certificate
- Database persistent across restarts
- TTS service reachable via VPN
- SSH password auth disabled
- Firewall blocking all non-essential ports

**Rationale**: Production backend infrastructure is the foundation for all other services. Security hardening must be done during initial setup.

---

#### 8. Vercel Frontend Deployment (F025 - 1-2 days)
**Why**: Need production frontend accessible to users.

**Dependencies**: Domain setup, backend deployment, NextAuth.js migration

**Tasks**:
- Create Vercel project and link Git repository
- Configure environment variables (API URL, NextAuth secret, OAuth keys)
- Setup custom domain (www.podforger.com)
- Configure build settings (Next.js output: standalone)
- Test deployment preview
- Promote to production
- Configure Vercel analytics (optional)

**Success Criteria**:
- Frontend accessible at www.podforger.com
- HTTPS working
- API calls reaching backend
- Authentication working
- Build times <5 minutes

**Rationale**: Vercel provides zero-config SSL, CDN, and CI/CD. Simplifies deployment and reduces operational overhead.

---

#### 9. Cloudflare R2 Storage Setup (1 day)
**Why**: Need object storage for audio files with S3-compatible API and no egress fees.

**Dependencies**: None

**Tasks**:
- Create Cloudflare R2 bucket (`podforger-audio-prod`)
- Generate R2 API keys (read/write)
- Update backend storage configuration to use R2
- Test audio upload/download
- Configure CORS for frontend audio player
- Setup lifecycle policy (delete files >90 days old)

**Success Criteria**:
- Audio files uploading to R2
- Frontend can stream audio from R2
- Costs <$5/month for 10GB storage
- CORS working for audio player

**Rationale**: R2 saves ~$200/month vs S3 by eliminating egress fees. Critical for cost-effective audio streaming.

---

### Week 4: Security & Validation

#### 10. Security Audit with AI Agents (F-SECURITY - 3-5 days)
**Why**: Comprehensive security review before public launch to identify vulnerabilities.

**Dependencies**: All critical features completed, NextAuth.js migrated

**Tasks**:
- Run automated security scanners (OWASP ZAP, SQLMap)
- AI Agent review of authentication flows
- AI Agent review of API endpoints for injection vulnerabilities
- AI Agent review of secrets management
- AI Agent review of infrastructure security
- Penetration testing (manual + AI-assisted)
- Fix all HIGH and CRITICAL findings
- Document all findings and remediations

**Success Criteria**:
- No HIGH or CRITICAL vulnerabilities remaining
- All MEDIUM vulnerabilities documented with mitigation plans
- Security audit report generated
- Infrastructure hardening checklist completed

**Rationale**: Security audit is the final gate before public launch. Prevents costly breaches and reputational damage.

---

## Task Organization by Phase

### Phase 1: External Services (Week 1)

**Goal**: Subscribe to all external services needed for production.

| Service             | Cost             | Priority | Time    | Status      |
|---------------------|------------------|----------|---------|-------------|
| Brevo (Email)       | $0-25/month      | HIGH     | 1 hour  | ⏳ Pending |
| Tavily (Search)     | $50/month        | MEDIUM   | 1 hour  | ⏳ Pending |
| Stripe (Payments)   | 2.9% + $0.30/txn | HIGH     | 2 hours | ⏳ Pending |
| Domain (Cloudflare) | $10/year         | HIGH     | 1 hour  | ⏳ Pending |

**Total Cost**: ~$75-85/month + domain
**Total Time**: ~5-6 hours
**Dependencies**: None (all can be done in parallel)

**Tasks**:
1. **Brevo Email Service**:
   - Sign up at sendinblue.com
   - Start with free tier (300 emails/day)
   - Generate SMTP credentials
   - Configure in backend `.env`: `BREVO_API_KEY=xxx`
   - Test email sending: registration, verification, password reset
   - Upgrade to paid plan when volume exceeds free tier

2. **Tavily Web Search API**:
   - Sign up at tavily.com
   - Choose Starter plan ($50/month, 3000 searches)
   - Generate API key
   - Configure in backend `.env`: `TAVILY_API_KEY=xxx`
   - Test search functionality in topic research

3. **Stripe Payment Processing**:
   - Sign up at stripe.com
   - Activate test mode account (no cost)
   - Generate test API keys
   - Configure in backend `.env`: `STRIPE_SECRET_KEY=sk_test_xxx`
   - Complete identity verification (required for production)
   - Generate production API keys (don't activate billing yet)

4. **Domain Registration**:
   - Sign up at cloudflare.com
   - Register `podforger.com` ($10/year)
   - Configure email routing for info@ and support@
   - Setup SPF/DKIM/DMARC records
   - Test email deliverability

**Why This Phase First**: External services often have manual approval steps (Stripe identity verification, domain registration). Starting early prevents delays later.

---

### Phase 2: Critical Features (Week 2)

**Goal**: Complete all blocking features required for basic functionality.

| Feature | Priority | Time | Dependencies | Status |
|---------|----------|------|--------------|--------|
| NextAuth.js Migration | CRITICAL | 3-4 days | None | ⏳ Pending |
| Email Verification | HIGH | 1-2 days | Brevo | ⏳ Pending |
| Rate Limiting | HIGH | 2-3 days | None | ⏳ Pending |
| Mobile Responsive | HIGH | 3-4 days | None | ⏳ Pending |
| Stripe Testing | HIGH | 2-3 days | Stripe account | ⏳ Pending |

**Total Time**: ~12-16 days (can parallelize some tasks)
**Dependencies**: Phase 1 external services

**Parallelization Strategy**:
- **Track 1**: NextAuth.js migration (3-4 days) → Security audit (3-5 days)
- **Track 2**: Mobile responsive design (3-4 days) → Testing (2-3 days)
- **Track 3**: Rate limiting (2-3 days) → Email verification (1-2 days) → Stripe testing (2-3 days)

**Why This Phase Second**: These features are blocking production launch and don't require infrastructure deployment. Can be developed and tested locally.

---

### Phase 3: Infrastructure Deployment (Week 3)

**Goal**: Deploy production infrastructure for backend, frontend, and storage.

| Component | Cost | Time | Dependencies | Status |
|-----------|------|------|--------------|--------|
| Domain & DNS | $10/year | 1 day | Phase 1 | ⏳ Pending |
| Hetzner VPS | $14/month | 2-3 days | Domain | ⏳ Pending |
| Vercel Frontend | $20/month | 1-2 days | VPS, NextAuth | ⏳ Pending |
| Cloudflare R2 | $5/month | 1 day | None | ⏳ Pending |

**Total Cost**: ~$90/month + domain
**Total Time**: ~5-7 days (mostly sequential)
**Dependencies**: Phase 1 complete, Phase 2 NextAuth.js done

**Sequential Order**:
1. Domain & DNS (1 day) → Enables SSL certificates
2. Hetzner VPS (2-3 days) → Backend API must be running for frontend
3. Cloudflare R2 (1 day, parallel with VPS)
4. Vercel Frontend (1-2 days) → Requires backend API endpoint

**Why This Phase Third**: Infrastructure deployment requires completed features (NextAuth.js) and external services (domain). Deploying too early wastes time on redeployments.

---

### Phase 4: Security Hardening (Week 4)

**Goal**: Comprehensive security review and hardening before public launch.

| Task | Priority | Time | Dependencies | Status |
|------|----------|------|--------------|--------|
| Security Audit (AI Agents) | CRITICAL | 3-5 days | All features done | ⏳ Pending |
| Infrastructure Hardening | HIGH | 2-3 days | VPS deployed | ⏳ Pending |
| Secrets Rotation | MEDIUM | 1 day | All services | ⏳ Pending |
| Monitoring Setup | MEDIUM | 1-2 days | VPS deployed | ⏳ Pending |

**Total Time**: ~7-11 days (some parallelization possible)
**Dependencies**: Phases 1-3 complete

**Security Checklist Items** (see SECURITY_HARDENING_CHECKLIST.md):
- Authentication security (NextAuth.js migration)
- Infrastructure security (SSH, firewall, Fail2ban)
- Application security (CORS, rate limiting, input validation)
- Secrets management (rotation, encryption)
- Monitoring and alerting

**Why This Phase Last**: Security audit must be done on complete, deployed system. Cannot audit features that don't exist yet.

---

### Phase 5: Testing & Validation (Ongoing)

**Goal**: Validate all features work correctly in production environment.

| Test Type | Priority | Time | Dependencies | Status |
|-----------|----------|------|--------------|--------|
| E2E Testing (Playwright) | HIGH | 2-3 days | Phase 2 done | ⏳ Pending |
| Load Testing | MEDIUM | 1-2 days | Phase 3 done | ⏳ Pending |
| Disaster Recovery Test | HIGH | 1 day | Backup strategy | ⏳ Pending |
| User Acceptance Testing | MEDIUM | 3-5 days | Phase 3 done | ⏳ Pending |

**Total Time**: ~7-11 days (parallel with Phase 4)
**Dependencies**: Features and infrastructure deployed

**Test Plan**:
1. **E2E Tests**: Registration, login, podcast creation, episode generation, payment
2. **Load Tests**: 100 concurrent users, TTS job queue under load
3. **Disaster Recovery**: Test database restore, VPS rebuild, TTS failover
4. **UAT**: Invite 10 beta users, gather feedback, fix critical issues

**Why Ongoing**: Testing should start as soon as features are deployed and continue through launch.

---

## External Services Setup

### 1. Brevo Email Service

**Purpose**: Transactional email (registration, verification, password reset, notifications)

**Why Brevo**:
- Free tier (300 emails/day) sufficient for early users
- Simple SMTP integration (already implemented in backend)
- Affordable scaling ($25/month for 20K emails)
- Better deliverability than self-hosted email

**Setup Steps**:
1. Sign up at sendinblue.com (now Brevo)
2. Verify sender domain (podforger.com) via DNS records
3. Generate SMTP credentials under Settings → SMTP & API
4. Configure backend `.env`:
   ```
   BREVO_SMTP_HOST=smtp-relay.brevo.com
   BREVO_SMTP_PORT=587
   BREVO_SMTP_USER=your-email@podforger.com
   BREVO_SMTP_PASSWORD=your-smtp-key
   ```
5. Test email sending from backend:
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/register \
     -H "Content-Type: application/json" \
     -d '{"email":"test@example.com","password":"test123"}'
   ```
6. Check email delivery in inbox and spam folder

**Cost Structure**:
- Free: 300 emails/day
- Lite: $25/month for 20K emails
- Premium: $65/month for 40K emails

**When to Upgrade**: When daily email volume consistently exceeds 250 emails/day.

**Alternative Considered**: AWS SES ($0.10 per 1000 emails) - rejected due to complexity of SPF/DKIM setup and IP reputation management.

---

### 2. Tavily Web Search API

**Purpose**: Web search for topic research and article discovery

**Why Tavily**:
- AI-optimized search results (better than raw Google results)
- Simpler API than Google Custom Search
- Includes content extraction (no need for separate scraping)
- 3000 searches/month sufficient for early users

**Setup Steps**:
1. Sign up at tavily.com
2. Choose Starter plan ($50/month)
3. Generate API key from dashboard
4. Configure backend `.env`:
   ```
   TAVILY_API_KEY=tvly-xxx
   ```
5. Test search functionality:
   ```python
   from tavily import TavilyClient
   client = TavilyClient(api_key="tvly-xxx")
   results = client.search("artificial intelligence news")
   ```

**Cost Structure**:
- Starter: $50/month for 3000 searches
- Pro: $150/month for 10K searches
- Enterprise: Custom pricing

**When to Upgrade**: When search volume exceeds 2500/month (83% utilization).

**Alternative Considered**: Google Custom Search API ($5 per 1000 queries) - rejected because Tavily provides AI-optimized results and content extraction in one API.

---

### 3. Stripe Payment Processing

**Purpose**: Subscription billing and payment processing

**Why Stripe**:
- Industry standard for SaaS subscriptions
- Comprehensive API and webhooks
- PCI compliance handled by Stripe
- Test mode for development
- Already 88% implemented in backend

**Setup Steps**:
1. Sign up at stripe.com
2. Complete identity verification (required for production)
3. Configure test mode:
   - Generate test API keys: Settings → Developers → API keys
   - Test secret key: `sk_test_xxx`
   - Test publishable key: `pk_test_xxx`
4. Configure backend `.env` for test mode:
   ```
   STRIPE_SECRET_KEY=sk_test_xxx
   STRIPE_PUBLISHABLE_KEY=pk_test_xxx
   STRIPE_WEBHOOK_SECRET=whsec_test_xxx
   ```
5. Test payment flow with test cards:
   - Success: `4242 4242 4242 4242`
   - Declined: `4000 0000 0000 0002`
6. Setup webhook endpoint: https://api.podforger.com/api/v1/webhooks/stripe
7. Test webhook delivery with Stripe CLI
8. Generate production API keys (don't activate until ready to charge)

**Cost Structure**:
- 2.9% + $0.30 per successful transaction
- No monthly fees
- Payout schedule: 7-day rolling (can reduce to daily after history)

**When to Activate Production**: After all features complete, security audit passed, and ready to accept real payments.

**Critical**: Never commit API keys to Git. Use environment variables only.

---

### 4. Domain & Email (Cloudflare)

**Purpose**: Production domain and email addresses

**Why Cloudflare**:
- Registrar at cost ($10/year for .com)
- Free email routing to Gmail
- Free CDN and DDoS protection
- Integrated DNS management

**Setup Steps**:
1. Sign up at cloudflare.com
2. Register `podforger.com` ($10/year)
3. Configure DNS records:
   ```
   A     @              → <Hetzner VPS IP>
   CNAME www            → @
   CNAME api            → @
   TXT   @              → "v=spf1 include:_spf.brevo.com ~all"
   ```
4. Setup email routing:
   - info@podforger.com → your-gmail@gmail.com
   - support@podforger.com → your-gmail@gmail.com
5. Configure SPF/DKIM/DMARC:
   - SPF: `v=spf1 include:_spf.brevo.com ~all`
   - DKIM: Copy from Brevo dashboard
   - DMARC: `v=DMARC1; p=quarantine; rua=mailto:dmarc@podforger.com`
6. Test email deliverability:
   - Send test email to info@podforger.com
   - Check Mail-Tester.com score (should be >8/10)

**Cost Structure**:
- Domain registration: $10/year
- Email routing: Free
- DNS management: Free
- CDN: Free (up to unlimited bandwidth)

**Email Forwarding Limits**: 200 emails/day to each destination (sufficient for early stage).

---

## Infrastructure Deployment

### Deployment Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        USERS                                    │
└────────────┬───────────────────────────────────┬────────────────┘
             │                                   │
             │ HTTPS                             │ HTTPS
             ▼                                   ▼
┌─────────────────────┐              ┌──────────────────────────┐
│   Vercel (Frontend) │              │  Hetzner VPS (Backend)   │
│   www.podforger.com │              │  api.podforger.com       │
│                     │              │                          │
│  - Next.js 16       │◄─────────────┤  - Nginx Reverse Proxy   │
│  - React 19         │   API Calls  │  - Docker Compose        │
│  - TanStack Query   │              │  - FastAPI Backend       │
│  - NextAuth.js      │              │  - PostgreSQL 15         │
└─────────────────────┘              │  - Worker Process        │
                                     └──────────┬───────────────┘
                                                │
                                                │ Tailscale VPN
                                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Home Server (TTS/LLM)                        │
│                                                                 │
│  - RTX 5090 GPU                                                 │
│  - VibeVoice TTS Service (Docker)                               │
│  - Ollama LLM Service                                           │
│  - Trafilatura API                                              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│              Cloudflare R2 (Object Storage)                     │
│              - Audio Files (MP3)                                │
│              - Cover Images                                     │
└─────────────────────────────────────────────────────────────────┘
```

### Component 1: Vercel Frontend

**Purpose**: Host Next.js frontend with CDN and automatic SSL

**Why Vercel**:
- Zero-config deployment for Next.js
- Automatic SSL certificates
- Global CDN (sub-100ms latency worldwide)
- CI/CD via Git integration
- Serverless functions for API routes (if needed)
- $20/month for hobby/pro tier

**Deployment Steps**:
1. Create Vercel account and link GitHub repository
2. Configure project settings:
   - Framework: Next.js
   - Build command: `npm run build`
   - Output directory: `.next`
   - Install command: `npm install`
3. Configure environment variables:
   ```
   NEXT_PUBLIC_API_URL=https://api.podforger.com
   NEXTAUTH_URL=https://www.podforger.com
   NEXTAUTH_SECRET=<generate-random-32-char-string>
   GOOGLE_CLIENT_ID=<from-google-cloud-console>
   GOOGLE_CLIENT_SECRET=<from-google-cloud-console>
   ```
4. Configure custom domain:
   - Add `www.podforger.com` in Vercel dashboard
   - Update Cloudflare DNS: `CNAME www → cname.vercel-dns.com`
5. Deploy preview branch and test
6. Promote to production

**Cost**: $20/month for Pro plan (100GB bandwidth, serverless functions)

**Why Not Self-Hosted**: Vercel provides CDN, SSL, and CI/CD out-of-box. Self-hosting would require Nginx configuration, Let's Encrypt setup, and manual deployments - not worth the complexity for $20/month.

---

### Component 2: Hetzner VPS Backend

**Purpose**: Host FastAPI backend, PostgreSQL database, and worker process

**Why Hetzner**:
- Best price/performance ratio in Europe
- CX31: 2 vCPU, 8GB RAM, 80GB SSD for $14/month
- Excellent network connectivity (1Gbps)
- Located in Germany (good privacy laws)
- Better value than AWS/GCP for small apps

**Server Specs** (CX31):
- 2 vCPU (AMD EPYC or Intel Xeon)
- 8GB RAM
- 80GB SSD
- 20TB traffic included
- IPv4 + IPv6

**Deployment Steps**:

1. **Provision VPS**:
   - Create Hetzner account
   - Deploy CX31 server in Falkenstein datacenter
   - Choose Ubuntu 22.04 LTS
   - Add SSH public key during setup
   - Note public IP address

2. **Initial Server Hardening** (Day 1):
   ```bash
   # SSH into server
   ssh root@<server-ip>

   # Update system
   apt update && apt upgrade -y

   # Create non-root user
   adduser deploy
   usermod -aG sudo deploy

   # Copy SSH key to deploy user
   mkdir -p /home/deploy/.ssh
   cp /root/.ssh/authorized_keys /home/deploy/.ssh/
   chown -R deploy:deploy /home/deploy/.ssh

   # Disable root login
   sed -i 's/PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config
   sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
   systemctl restart sshd

   # Setup firewall
   ufw allow 22/tcp   # SSH
   ufw allow 80/tcp   # HTTP
   ufw allow 443/tcp  # HTTPS
   ufw enable

   # Install Fail2ban
   apt install fail2ban -y
   systemctl enable fail2ban
   ```

3. **Install Docker**:
   ```bash
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sh get-docker.sh

   # Add deploy user to docker group
   usermod -aG docker deploy

   # Install Docker Compose
   apt install docker-compose-plugin -y
   ```

4. **Install Nginx**:
   ```bash
   apt install nginx certbot python3-certbot-nginx -y

   # Configure Nginx reverse proxy
   cat > /etc/nginx/sites-available/podforger << 'EOF'
   server {
       listen 80;
       server_name api.podforger.com;

       location / {
           proxy_pass http://localhost:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   EOF

   ln -s /etc/nginx/sites-available/podforger /etc/nginx/sites-enabled/
   nginx -t
   systemctl reload nginx

   # Get SSL certificate
   certbot --nginx -d api.podforger.com --email your-email@example.com --agree-tos --non-interactive
   ```

5. **Deploy Application**:
   ```bash
   # Clone repository
   su - deploy
   cd /home/deploy
   git clone https://github.com/your-username/podforger.git
   cd podforger

   # Create .env file
   cp backend/.env.example backend/.env
   nano backend/.env  # Fill in production values

   # Start services
   docker compose up -d

   # Run migrations
   docker compose exec backend alembic upgrade head

   # Check logs
   docker compose logs -f
   ```

6. **Setup Tailscale VPN** (for TTS communication):
   ```bash
   # Install Tailscale
   curl -fsSL https://tailscale.com/install.sh | sh

   # Authenticate
   sudo tailscale up

   # Note Tailscale IP
   tailscale ip -4
   ```

**Cost**: $14/month for CX31

**Monitoring**: Install basic monitoring (disk space, memory, CPU) using `htop` and Docker stats. More advanced monitoring can be added later (Prometheus, Grafana).

**Backup**: Database backups via cron job (see Backup Strategy section).

---

### Component 3: Cloudflare R2 Storage

**Purpose**: Object storage for audio files and cover images

**Why R2**:
- S3-compatible API (drop-in replacement)
- No egress fees (vs $90/TB on S3)
- $0.015/GB/month for storage
- First 10GB free
- Saves ~$200/month vs S3 for audio streaming

**Setup Steps**:

1. **Create R2 Bucket**:
   - Login to Cloudflare dashboard
   - Navigate to R2 → Create bucket
   - Bucket name: `podforger-audio-prod`
   - Location: Automatic (Cloudflare chooses optimal location)

2. **Generate API Keys**:
   - R2 → Manage R2 API Tokens → Create API Token
   - Permissions: Read & Write for `podforger-audio-prod`
   - Copy Access Key ID and Secret Access Key

3. **Configure Backend**:
   ```bash
   # Update backend/.env
   STORAGE_BACKEND=s3
   AWS_ACCESS_KEY_ID=<r2-access-key-id>
   AWS_SECRET_ACCESS_KEY=<r2-secret-key>
   AWS_S3_BUCKET_NAME=podforger-audio-prod
   AWS_S3_REGION_NAME=auto
   AWS_S3_ENDPOINT_URL=https://<account-id>.r2.cloudflarestorage.com
   ```

4. **Configure CORS** (for frontend audio player):
   ```json
   [
     {
       "AllowedOrigins": ["https://www.podforger.com"],
       "AllowedMethods": ["GET", "HEAD"],
       "AllowedHeaders": ["*"],
       "MaxAgeSeconds": 3600
     }
   ]
   ```

5. **Test Upload/Download**:
   ```python
   import boto3

   s3 = boto3.client(
       "s3",
       endpoint_url="https://<account-id>.r2.cloudflarestorage.com",
       aws_access_key_id="<r2-access-key-id>",
       aws_secret_access_key="<r2-secret-key>"
   )

   # Upload test file
   s3.upload_file("test.mp3", "podforger-audio-prod", "test.mp3")

   # Generate presigned URL
   url = s3.generate_presigned_url(
       "get_object",
       Params={"Bucket": "podforger-audio-prod", "Key": "test.mp3"},
       ExpiresIn=3600
   )
   ```

6. **Configure Lifecycle Policy** (optional):
   - Delete files older than 90 days
   - Move to infrequent access tier after 30 days (when available)

**Cost Estimate**:
- 10GB storage: $0.15/month
- 100GB transfer: $0 (no egress fees)
- **Total**: ~$5/month

**Why Not Self-Hosted**: Audio streaming generates high egress traffic. R2's zero egress fees save $200+/month compared to S3 or self-hosted storage with bandwidth costs.

---

### Component 4: Home Server TTS/LLM

**Purpose**: GPU-accelerated TTS and LLM inference

**Why Home Server**:
- Already have RTX 5090 GPU ($2000 investment)
- TTS inference costs $0/month vs $300-500/month on cloud GPU
- Low latency (local inference <1s vs 2-5s cloud)
- No vendor lock-in

**Current Status**: Already deployed and running (documented in architecture.md)

**Integration**:
- Tailscale VPN for secure communication with Hetzner VPS
- Backend submits jobs to `tts_jobs` table
- TTS worker polls database, processes jobs, updates status
- Async architecture prevents backend blocking (DD-16)

**Disaster Recovery**: If home server down, backend can fallback to cloud TTS (OpenAI, ElevenLabs) with higher cost but maintained service.

**No Changes Needed**: Home server deployment already complete and working.

---

## Security Hardening

**See SECURITY_HARDENING_CHECKLIST.md for detailed checklist.**

### Critical Security Tasks

1. **NextAuth.js Migration** (Week 1, CRITICAL)
   - Remove JWT from localStorage
   - Implement httpOnly cookie sessions
   - Add Google OAuth provider
   - Update all auth flows

2. **Infrastructure Hardening** (Week 3, HIGH)
   - SSH key-only access
   - Firewall configuration (UFW)
   - Fail2ban installation
   - Disable root login
   - Regular security updates

3. **Application Security** (Week 2-4, HIGH)
   - Rate limiting enforcement
   - CORS configuration
   - Input validation and sanitization
   - Prompt injection detection
   - SQL injection prevention (parameterized queries)

4. **Secrets Management** (Week 3, MEDIUM)
   - Environment variables only (no hardcoded secrets)
   - Rotate API keys every 90 days
   - Encrypt secrets in backups
   - Use password manager for storage

5. **Security Audit** (Week 4, CRITICAL)
   - AI Agent automated scans
   - Manual penetration testing
   - OWASP ZAP scanning
   - SQLMap testing
   - Fix all HIGH/CRITICAL findings

**Security Audit is a HARD GATE**: Cannot launch until all HIGH/CRITICAL vulnerabilities are fixed.

---

## Backup & Disaster Recovery

**See BACKUP_DISASTER_RECOVERY_GUIDE.md for detailed procedures.**

### Backup Strategy Overview

| Data Type | Frequency | Retention | Location | RTO | RPO |
|-----------|-----------|-----------|----------|-----|-----|
| Database | Daily | 7d+4w+12m | R2 | 30min | 24hr |
| Audio Files | N/A (immutable) | 90 days | R2 | 0min | 0min |
| Application Code | On commit | Infinite | GitHub | 15min | 0min |
| Secrets | Manual | Infinite | Password Mgr | 60min | 1wk |

**Recovery Time Objective (RTO)**: How long to restore service
**Recovery Point Objective (RPO)**: How much data loss is acceptable

### Backup Automation

**Daily Database Backup** (cron job on Hetzner VPS):
```bash
#!/bin/bash
# /home/deploy/scripts/backup-db.sh

DATE=$(date +%Y%m%d)
BACKUP_FILE="podforger-db-${DATE}.sql.gz"

# Dump database
docker compose exec -T postgres pg_dump -U podforger podforger | gzip > /tmp/${BACKUP_FILE}

# Upload to R2
aws s3 cp /tmp/${BACKUP_FILE} s3://podforger-backups-prod/database/${BACKUP_FILE} \
  --endpoint-url https://<account-id>.r2.cloudflarestorage.com

# Delete local file
rm /tmp/${BACKUP_FILE}

# Delete backups older than 7 days (daily)
aws s3 ls s3://podforger-backups-prod/database/ --endpoint-url https://<account-id>.r2.cloudflarestorage.com | \
  awk '{print $4}' | head -n -7 | xargs -I {} aws s3 rm s3://podforger-backups-prod/database/{} \
  --endpoint-url https://<account-id>.r2.cloudflarestorage.com
```

**Crontab**:
```cron
# Daily database backup at 2 AM
0 2 * * * /home/deploy/scripts/backup-db.sh >> /var/log/backup.log 2>&1
```

### Disaster Recovery Scenarios

1. **Database Corruption** (RTO: 30 min, RPO: 24 hr)
   - Stop backend containers
   - Restore from latest R2 backup
   - Restart containers
   - Verify data integrity

2. **VPS Failure** (RTO: 60 min, RPO: 24 hr)
   - Provision new Hetzner VPS
   - Run infrastructure setup scripts
   - Restore database from R2 backup
   - Update DNS to new IP
   - Restart services

3. **Home Server Down** (RTO: 15 min, RPO: 0 min)
   - Backend automatically queues TTS jobs
   - When server returns, jobs process normally
   - OR switch to cloud TTS temporarily (higher cost)

4. **Ransomware** (RTO: 4 hr, RPO: 24 hr)
   - Isolate infected systems
   - Rebuild from clean OS images
   - Restore database from R2 backup
   - Rotate all secrets and API keys
   - Audit for backdoors

**Testing**: Run disaster recovery test once before launch to validate procedures.

---

## Testing & Validation

### Testing Strategy

| Test Type | Coverage | Frequency | Owner | Status |
|-----------|----------|-----------|-------|--------|
| Unit Tests | 80%+ | Every commit | CI/CD | ✅ Done |
| Integration Tests | 60%+ | Every commit | CI/CD | ✅ Done |
| E2E Tests (Playwright) | Critical paths | Before deploy | Manual | ⏳ Pending |
| Load Tests | 100 concurrent users | Before launch | Manual | ⏳ Pending |
| Security Tests | OWASP Top 10 | Week 4 | Manual + AI | ⏳ Pending |
| Disaster Recovery | All scenarios | Once before launch | Manual | ⏳ Pending |

### E2E Test Scenarios (Playwright)

**Critical User Flows** (must work before launch):

1. **Registration & Email Verification**:
   - User registers with email/password
   - Receives verification email within 30s
   - Clicks verification link
   - Successfully logs in

2. **Podcast Creation**:
   - User creates new podcast
   - Selects content areas
   - Chooses casters
   - Saves podcast configuration

3. **Episode Generation**:
   - User triggers episode generation
   - Backend creates TTS jobs
   - User sees generation progress
   - Audio player loads and plays episode

4. **Payment Flow** (Stripe test mode):
   - User views pricing page
   - Selects tier
   - Enters test credit card
   - Successfully subscribes
   - Webhook updates user tier

5. **Account Management**:
   - User updates profile
   - Changes password
   - Manages email preferences
   - Cancels subscription

**Test Data**: Use Stripe test cards and test email addresses (mailosaur.com for automated email testing).

**Playwright Configuration**:
```typescript
// playwright.config.ts
export default {
  testDir: './frontend/tests/e2e',
  timeout: 30000,
  retries: 2,
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'webkit', use: { ...devices['iPhone 12'] } },
  ],
};
```

---

### Load Testing

**Goal**: Validate system handles 100 concurrent users without degradation.

**Tool**: k6 or Locust

**Test Scenario**:
```javascript
// load-test.js (k6)
import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '2m', target: 10 },   // Ramp up to 10 users
    { duration: '5m', target: 50 },   // Ramp up to 50 users
    { duration: '5m', target: 100 },  // Ramp up to 100 users
    { duration: '5m', target: 100 },  // Stay at 100 users
    { duration: '2m', target: 0 },    // Ramp down to 0 users
  ],
};

export default function () {
  // Test API endpoints
  let loginRes = http.post('https://api.podforger.com/api/v1/auth/login', {
    email: 'test@example.com',
    password: 'test123',
  });

  check(loginRes, {
    'status is 200': (r) => r.status === 200,
    'response time < 500ms': (r) => r.timings.duration < 500,
  });

  sleep(1);

  let podcastsRes = http.get('https://api.podforger.com/api/v1/podcasts', {
    headers: { Authorization: `Bearer ${loginRes.json('access_token')}` },
  });

  check(podcastsRes, {
    'status is 200': (r) => r.status === 200,
    'response time < 1000ms': (r) => r.timings.duration < 1000,
  });

  sleep(2);
}
```

**Success Criteria**:
- 95th percentile response time <500ms for API calls
- 99th percentile response time <2000ms
- 0% error rate
- Database connections <80% pool capacity
- CPU usage <70% average
- Memory usage <80%

**When to Run**: After infrastructure deployment, before launch.

---

### User Acceptance Testing (UAT)

**Goal**: Validate real users can successfully use the platform.

**Plan**:
1. Invite 10 beta users (friends, colleagues, early interested users)
2. Provide instructions: create podcast, generate episode, provide feedback
3. Collect feedback via Google Form or Typeform
4. Fix CRITICAL and HIGH priority issues
5. Document MEDIUM/LOW issues for post-launch

**Feedback Questions**:
- Registration process: Easy? Confusing? Bugs?
- Podcast creation: Intuitive? Clear? Missing features?
- Episode generation: Fast enough? Audio quality good?
- Payment flow: Trustworthy? Prices clear? Issues?
- Overall experience: Would you recommend? What's missing?

**Timeline**: 3-5 days after infrastructure deployment.

---

## Cost Analysis

### Monthly Recurring Costs

| Service | Cost | Notes |
|---------|------|-------|
| **Infrastructure** | | |
| Vercel (Frontend) | $20 | Pro plan, 100GB bandwidth |
| Hetzner VPS (Backend) | $14 | CX31, 2vCPU, 8GB RAM |
| Cloudflare R2 (Storage) | $5 | ~10GB audio files |
| **External Services** | | |
| Brevo (Email) | $0-25 | Free tier initially, scale to Lite |
| Tavily (Search) | $50 | Starter plan, 3000 searches |
| Stripe (Payments) | 2.9% + $0.30/txn | No monthly fee |
| **Domain** | | |
| podforger.com | $0.83 | $10/year amortized |
| **Total (Initial)** | **~$90-115/month** | Before user growth |
| **Total (Scaled)** | **~$140-165/month** | After 100 users |

### One-Time Costs

| Item | Cost | Notes |
|------|------|-------|
| Domain Registration | $10 | podforger.com for 1 year |
| SSL Certificates | $0 | Let's Encrypt (free) |
| Development Tools | $0 | All open source |
| **Total** | **$10** | |

### Cost Savings vs All-Cloud

| Scenario | Cost | Savings |
|----------|------|---------|
| All-Cloud (AWS/GCP GPU) | $300-500/month | Baseline |
| Hybrid (Home GPU) | $90-165/month | **$200-400/month saved** |
| Annual Savings | | **$2400-4800/year** |

### Revenue Break-Even Analysis

**Assumptions**:
- Subscription: $10/month per user
- Transaction fee: $0.30 + 2.9% = ~$0.60 per user
- Net revenue: $9.40/month per user

**Break-Even**:
- Initial costs: $90-115/month
- Break-even users: **10-13 paying users**
- Scaled costs: $140-165/month
- Break-even users: **15-18 paying users**

**Profitability**: After 20 paying users, monthly profit = $188-$380.

---

## Timeline & Dependencies

### Overall Timeline: 4-5 Weeks

```
WEEK 1: Foundation & Authentication
├─ Day 1-2: External services (Brevo, Tavily, Stripe, Domain)
├─ Day 3-4: NextAuth.js migration (CRITICAL PATH)
├─ Day 4-5: Email verification
└─ Day 5: Rate limiting testing

WEEK 2: Core Features
├─ Day 1-3: Mobile responsive design
├─ Day 3-4: Stripe integration testing
├─ Day 4-5: E2E test writing
└─ Day 5: Feature freeze for deployment

WEEK 3: Infrastructure Deployment
├─ Day 1: Domain & DNS setup
├─ Day 2-3: Hetzner VPS deployment + hardening
├─ Day 3: Cloudflare R2 setup (parallel)
├─ Day 4-5: Vercel frontend deployment
└─ Day 5: Integration testing

WEEK 4: Security & Validation
├─ Day 1-2: Security audit with AI Agents
├─ Day 2-3: Fix HIGH/CRITICAL vulnerabilities
├─ Day 3: Load testing
├─ Day 4: Disaster recovery test
└─ Day 5: Launch readiness review

WEEK 5 (Optional): Beta Testing
├─ Day 1-3: User acceptance testing (10 beta users)
├─ Day 4-5: Fix critical feedback issues
└─ Day 5: Public launch
```

### Critical Path Dependencies

```
START
│
├─ External Services (Week 1) ──┐
│                               │
├─ NextAuth.js Migration ───────┼─> Email Verification ──┐
│         (CRITICAL)            │                        │
│                               │                        │
├─ Mobile Responsive ───────────┤                        │
│                               │                        │
├─ Rate Limiting ───────────────┼─> Stripe Testing ──────┼─> Feature Freeze
│                               │                        │
│                               │                        │
└─ Domain Setup ────────────────┴─> Hetzner VPS ─────────┼─> Vercel Deploy
                                    (Week 3)             │
                                         │               │
                                         ├─> R2 Setup ───┤
                                         │               │
                                         └───────────────┼─> Security Audit
                                                         │    (Week 4)
                                                         │
                                                         ├─> Load Testing
                                                         │
                                                         ├─> DR Test
                                                         │
                                                         └─> LAUNCH
```

### Parallelization Opportunities

**Week 1** (3 parallel tracks):
- Track A: External services setup (1-2 days)
- Track B: NextAuth.js migration (3-4 days) → Email verification (1-2 days)
- Track C: Rate limiting testing (2-3 days)

**Week 2** (2 parallel tracks):
- Track A: Mobile responsive (3-4 days) → E2E tests (2-3 days)
- Track B: Stripe testing (2-3 days) → Load test prep (1-2 days)

**Week 3** (2 parallel tracks):
- Track A: Domain + Hetzner VPS (3-4 days) → Vercel deploy (1-2 days)
- Track B: R2 setup (1 day) → Integration testing (2-3 days)

**Week 4** (Sequential):
- Security audit MUST complete before launch
- Load testing depends on deployed infrastructure
- DR testing depends on backup implementation

**Total Calendar Time**: 4-5 weeks with parallelization, 7-9 weeks sequential.

---

## Risk Assessment

### HIGH Risk Items

| Risk | Impact | Mitigation | Owner |
|------|--------|------------|-------|
| NextAuth.js migration breaks auth | Users can't login | Thorough testing, rollback plan | Dev |
| Stripe production activation delayed | Can't charge users | Apply early, have backup plan | Dev |
| Security vulnerabilities found late | Delayed launch | Security audit in Week 4 | Security Agent |
| Database backup failure | Data loss | Test restore before launch | Dev |
| Load testing reveals performance issues | Poor UX | Run early in Week 3, optimize | Dev |

### MEDIUM Risk Items

| Risk | Impact | Mitigation | Owner |
|------|--------|------------|-------|
| Brevo email deliverability issues | Emails in spam | Configure SPF/DKIM correctly | Dev |
| Home server TTS downtime | Episode generation delays | Fallback to cloud TTS | Dev |
| R2 storage costs higher than expected | Budget overrun | Monitor usage, set alerts | Dev |
| Mobile responsive issues on iOS | iOS users frustrated | Test on real devices | Dev |
| UAT reveals UX issues | Launch delays | Start UAT early in Week 5 | Dev |

### LOW Risk Items

| Risk | Impact | Mitigation | Owner |
|------|--------|------------|-------|
| Domain registration delayed | Can't deploy | Register on Day 1 | Dev |
| Hetzner VPS provisioning slow | Deployment delayed | Allow 1-2 day buffer | Dev |
| Vercel deployment issues | Frontend broken | Use preview deploys first | Dev |

---

## Launch Readiness Checklist

### Pre-Launch Gates (All Must Be GREEN)

- [ ] **Authentication**: NextAuth.js with httpOnly cookies implemented and tested
- [ ] **Security Audit**: All HIGH/CRITICAL vulnerabilities fixed
- [ ] **Email Verification**: Working end-to-end with Brevo
- [ ] **Payment Processing**: Stripe test mode working, production keys configured
- [ ] **Infrastructure**: All services deployed and accessible via HTTPS
- [ ] **Backup Strategy**: Daily database backups running and tested
- [ ] **Disaster Recovery**: At least one DR scenario tested successfully
- [ ] **Mobile Responsive**: All pages usable on 375px width
- [ ] **Load Testing**: 100 concurrent users without errors
- [ ] **E2E Tests**: All critical user flows passing
- [ ] **Monitoring**: Basic metrics (CPU, memory, disk) visible
- [ ] **Documentation**: README updated with production setup

### Launch Day Checklist

- [ ] Activate Stripe production mode (enable billing)
- [ ] Update OpenGraph tags for social sharing
- [ ] Test payment flow one final time
- [ ] Monitor error logs for first hour
- [ ] Announce launch (social media, email list)
- [ ] Monitor user registrations and feedback
- [ ] Be available for quick fixes

---

## Post-Launch Tasks (Week 6+)

### Immediate (First Week After Launch)

- [ ] Monitor server metrics (CPU, memory, disk, database connections)
- [ ] Fix any critical bugs reported by users
- [ ] Respond to user feedback and support requests
- [ ] Track conversion funnel (signups → paid users)
- [ ] Optimize any performance bottlenecks found

### Short-Term (First Month)

- [ ] Implement user feedback (UX improvements, missing features)
- [ ] Add analytics and tracking (Google Analytics, Mixpanel)
- [ ] Setup automated monitoring alerts (Uptime Robot, PagerDuty)
- [ ] Improve documentation based on user questions
- [ ] Scale infrastructure if needed (upgrade VPS, increase R2 storage)

### Medium-Term (Months 2-3)

- [ ] Add advanced features (scheduled episodes, RSS feed publishing)
- [ ] Implement referral program
- [ ] SEO optimization (blog posts, backlinks)
- [ ] Marketing campaigns (content marketing, paid ads)
- [ ] Community building (Discord, forums)

### Long-Term (Months 4+)

- [ ] Mobile app development (React Native)
- [ ] API for third-party integrations
- [ ] White-label solution for enterprises
- [ ] Advanced analytics dashboard
- [ ] Multi-language support

---

## Resources & References

### Documentation
- `docs/architecture.md` - System architecture and tech stack
- `docs/AI_DEVELOPMENT_STRATEGY.md` - Workflow A/B decision trees
- `docs/db_datamodel.md` - Database schema (18 tables)
- `docs/project_roadmap.md` - Feature completion status

### Design Documents
- `docs/design/DD-16-TTS-Async-Architecture.md` - Async TTS job pattern
- `docs/design/DD-18-Prompt-Management.md` - Database-driven prompts

### External Services
- Brevo: https://www.brevo.com/
- Tavily: https://tavily.com/
- Stripe: https://stripe.com/
- Cloudflare: https://cloudflare.com/
- Hetzner: https://www.hetzner.com/
- Vercel: https://vercel.com/

### Tools
- Playwright: https://playwright.dev/
- k6 Load Testing: https://k6.io/
- OWASP ZAP: https://www.zaproxy.org/
- Fail2ban: https://www.fail2ban.org/

---

## Appendix: Quick Reference Commands

### Backend Development
```bash
# Run backend locally
docker compose up backend

# Run tests
pytest --cov=backend --cov-report=term-missing

# Create migration
alembic revision -m "description"

# Apply migrations
alembic upgrade head

# Lint & type check
ruff check backend/ && mypy backend/
```

### Frontend Development
```bash
# Run frontend locally
cd frontend && npm run dev

# Run E2E tests
npm run test

# Type check
npm run type-check

# Build for production
npm run build
```

### Deployment
```bash
# SSH into VPS
ssh deploy@api.podforger.com

# Check service status
docker compose ps

# View logs
docker compose logs -f backend

# Restart services
docker compose restart

# Run database backup
/home/deploy/scripts/backup-db.sh
```

### Monitoring
```bash
# Check disk space
df -h

# Check memory usage
free -h

# Check CPU usage
htop

# Check Docker stats
docker stats

# Check firewall status
sudo ufw status

# Check Fail2ban status
sudo fail2ban-client status
```

---

**End of Production Readiness Roadmap**

**Next Steps**:
1. Read BACKUP_DISASTER_RECOVERY_GUIDE.md for detailed backup procedures
2. Read SECURITY_HARDENING_CHECKLIST.md for security tasks
3. Start with Week 1 tasks (external services + NextAuth.js migration)

**Questions? Issues?**
- Create GitHub issue for bugs
- Review documentation in `docs/` directory
- Check project roadmap for feature status
