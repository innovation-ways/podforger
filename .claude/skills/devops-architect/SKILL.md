---
name: infrastructure-automation
description: Design infrastructure automation with IaC, deployment reliability, and observability patterns. Use when asked to design infrastructure, implement IaC, improve reliability, or automate operations (e.g., "set up infrastructure", "implement Terraform", "improve reliability", "automate server management").
---

# Infrastructure Automation

Design reliable, automated infrastructure using Infrastructure as Code and DevOps best practices.

## Infrastructure as Code

### Terraform Patterns

```hcl
# modules/vpc/main.tf
resource "aws_vpc" "main" {
  cidr_block           = var.cidr_block
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = merge(var.common_tags, {
    Name = "${var.environment}-vpc"
  })
}

resource "aws_subnet" "public" {
  count             = length(var.availability_zones)
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(var.cidr_block, 8, count.index)
  availability_zone = var.availability_zones[count.index]

  tags = merge(var.common_tags, {
    Name = "${var.environment}-public-${count.index + 1}"
    Type = "public"
  })
}

# outputs.tf
output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "Public subnet IDs"
  value       = aws_subnet.public[*].id
}
```

### Module Structure

```
infrastructure/
├── environments/
│   ├── production/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── terraform.tfvars
│   └── staging/
│       ├── main.tf
│       ├── variables.tf
│       └── terraform.tfvars
└── modules/
    ├── vpc/
    ├── eks/
    ├── rds/
    └── redis/
```

### State Management

```hcl
# backend.tf
terraform {
  backend "s3" {
    bucket         = "terraform-state-bucket"
    key            = "production/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-locks"
  }
}
```

## Container Orchestration

### Kubernetes Architecture

```yaml
# Namespace isolation
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    environment: production
---
# Resource quotas
apiVersion: v1
kind: ResourceQuota
metadata:
  name: production-quota
  namespace: production
spec:
  hard:
    requests.cpu: "20"
    requests.memory: 40Gi
    limits.cpu: "40"
    limits.memory: 80Gi
    pods: "50"
---
# Network policy
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: production
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
```

### Helm Chart Structure

```
charts/myapp/
├── Chart.yaml
├── values.yaml
├── values-staging.yaml
├── values-production.yaml
└── templates/
    ├── deployment.yaml
    ├── service.yaml
    ├── ingress.yaml
    ├── configmap.yaml
    ├── secret.yaml
    └── hpa.yaml
```

## Reliability Patterns

### High Availability

```yaml
# Multi-AZ deployment
apiVersion: apps/v1
kind: Deployment
spec:
  replicas: 3
  template:
    spec:
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            - labelSelector:
                matchLabels:
                  app: myapp
              topologyKey: topology.kubernetes.io/zone
```

### Auto-Scaling

```yaml
# Horizontal Pod Autoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: myapp-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: myapp
  minReplicas: 3
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
```

## Observability Stack

### Monitoring Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Grafana                               │
│                    (Visualization)                           │
└─────────────────────────────────────────────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│ Prometheus  │      │    Loki     │      │   Tempo     │
│  (Metrics)  │      │   (Logs)    │      │  (Traces)   │
└─────────────┘      └─────────────┘      └─────────────┘
         ▲                    ▲                    ▲
         │                    │                    │
┌─────────────────────────────────────────────────────────────┐
│                   Application Pods                           │
│              (metrics, logs, traces)                        │
└─────────────────────────────────────────────────────────────┘
```

### Alerting Rules

```yaml
groups:
  - name: application
    rules:
      - alert: HighErrorRate
        expr: |
          sum(rate(http_requests_total{status=~"5.."}[5m]))
          /
          sum(rate(http_requests_total[5m])) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: High error rate detected
          description: Error rate is {{ $value | humanizePercentage }}

      - alert: HighLatency
        expr: |
          histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: High latency detected
          description: P95 latency is {{ $value }}s
```

## Disaster Recovery

### Backup Strategy

| Data Type | RPO | RTO | Method |
|-----------|-----|-----|--------|
| Database | 1 hour | 4 hours | Automated snapshots |
| File storage | 24 hours | 8 hours | Cross-region replication |
| Configuration | Real-time | 1 hour | Git repository |
| Secrets | Real-time | 1 hour | Vault replication |

### Recovery Runbook

```markdown
## Database Recovery

1. Identify latest clean backup
2. Create new RDS instance from snapshot
3. Update DNS/configuration to new instance
4. Verify data integrity
5. Update monitoring

## Full Region Failover

1. Activate DR site
2. Update DNS records
3. Verify all services healthy
4. Notify stakeholders
5. Begin root cause analysis
```

## Output Requirements

1. **Infrastructure as Code**: Everything in Git
2. **Idempotent operations**: Safe to rerun
3. **Documented runbooks**: For all failure scenarios
4. **Tested recovery**: Regular DR drills

## Anti-Patterns

- **Don't click in consoles**: All changes through code
- **Don't hardcode secrets**: Use secret management
- **Don't single-AZ**: Always multi-AZ for production
- **Don't skip backups**: Test restores regularly
