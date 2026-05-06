---
name: hybrid-cloud-architecture
description: Design multi-cloud and hybrid cloud solutions across AWS, Azure, GCP, and private infrastructure. Use when asked to design multi-cloud architecture, plan hybrid connectivity, optimize workload placement, or migrate between clouds (e.g., "multi-cloud strategy", "connect on-prem to cloud", "cloud migration plan", "hybrid architecture").
---

# Hybrid Cloud Architecture

Design scalable hybrid and multi-cloud solutions with optimal workload placement and connectivity.

## Multi-Cloud Strategy

### Cloud Selection Matrix

| Criteria | AWS | Azure | GCP |
|----------|-----|-------|-----|
| **Compute** | EC2, ECS, EKS | VMs, AKS | GCE, GKE |
| **Serverless** | Lambda | Functions | Cloud Functions |
| **Database** | RDS, DynamoDB | SQL DB, Cosmos | Cloud SQL, Spanner |
| **AI/ML** | SageMaker | Azure ML | Vertex AI |
| **Strength** | Breadth, maturity | Enterprise, hybrid | Data, ML |

### Workload Placement Decision

```
┌─────────────────────────────────────────────────────────────┐
│                  Workload Placement Decision                 │
├─────────────────────────────────────────────────────────────┤
│ Data Residency Requirements?                                │
│   └── Yes → Region-specific cloud or on-prem               │
│                                                             │
│ Latency Critical (< 10ms)?                                  │
│   └── Yes → Edge or on-prem                                │
│                                                             │
│ Existing Cloud Investment?                                  │
│   └── Yes → Prefer existing provider                       │
│                                                             │
│ Specialized Service Needed?                                 │
│   └── Yes → Best-of-breed provider                         │
│                                                             │
│ Cost Optimization Priority?                                 │
│   └── Yes → Compare pricing, consider spot/preemptible     │
└─────────────────────────────────────────────────────────────┘
```

## Hybrid Connectivity

### Network Architecture

```
┌─────────────────┐     VPN/Direct Connect     ┌─────────────────┐
│   On-Premises   │◄──────────────────────────►│      AWS        │
│   Data Center   │                            │     VPC         │
└────────┬────────┘                            └────────┬────────┘
         │                                              │
         │                                              │
         │     Express Route                           │ VPC Peering
         │◄────────────────────────►┌─────────────────┐│
         │                          │     Azure       ││
         │                          │     VNet        │◄┘
         │                          └────────┬────────┘
         │                                   │
         │     Cloud Interconnect            │
         └──────────────────────────────────►│
                                    ┌────────┴────────┐
                                    │      GCP        │
                                    │      VPC        │
                                    └─────────────────┘
```

### VPN Configuration (AWS)

```hcl
# AWS Site-to-Site VPN
resource "aws_vpn_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "hybrid-vpn-gateway"
  }
}

resource "aws_customer_gateway" "on_prem" {
  bgp_asn    = 65000
  ip_address = var.on_prem_gateway_ip
  type       = "ipsec.1"
}

resource "aws_vpn_connection" "main" {
  vpn_gateway_id      = aws_vpn_gateway.main.id
  customer_gateway_id = aws_customer_gateway.on_prem.id
  type                = "ipsec.1"
  static_routes_only  = false
}
```

## Data Synchronization

### Cross-Cloud Data Patterns

```yaml
# Data synchronization strategies
strategies:
  real_time:
    pattern: "Event-driven replication"
    tools: ["Kafka", "Debezium", "Cloud Pub/Sub"]
    latency: "< 1 second"
    use_case: "Active-active databases"

  batch:
    pattern: "Scheduled ETL"
    tools: ["Airflow", "AWS Glue", "Data Factory"]
    latency: "Minutes to hours"
    use_case: "Analytics, reporting"

  async:
    pattern: "Queue-based"
    tools: ["SQS", "Service Bus", "Cloud Tasks"]
    latency: "Seconds"
    use_case: "Decoupled processing"
```

### Multi-Cloud Database

```yaml
# CockroachDB multi-region deployment
apiVersion: crdb.cockroachlabs.com/v1alpha1
kind: CrdbCluster
metadata:
  name: global-cluster
spec:
  regions:
    - name: aws-us-east-1
      nodes: 3
    - name: gcp-us-central1
      nodes: 3
    - name: azure-eastus
      nodes: 3
  survivabilityGoal: region
```

## Cost Optimization

### Multi-Cloud Cost Strategy

| Strategy | Description | Savings |
|----------|-------------|---------|
| Spot/Preemptible | Use for batch, stateless | 60-90% |
| Reserved/Committed | For steady-state workloads | 30-60% |
| Right-sizing | Match instance to workload | 20-40% |
| Auto-scaling | Scale down when not needed | Variable |
| Storage tiering | Move cold data to cheaper storage | 50-80% |

### Cost Allocation Tags

```hcl
# Consistent tagging across clouds
locals {
  common_tags = {
    environment = var.environment
    project     = var.project_name
    cost_center = var.cost_center
    owner       = var.team_email
    managed_by  = "terraform"
  }
}
```

## Security Across Clouds

### Identity Federation

```yaml
# AWS IAM Identity Provider for Azure AD
resource "aws_iam_saml_provider" "azure_ad" {
  name                   = "AzureAD"
  saml_metadata_document = file("azure-ad-metadata.xml")
}

# Cross-cloud role assumption
resource "aws_iam_role" "cross_cloud" {
  name = "CrossCloudAccess"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Federated = aws_iam_saml_provider.azure_ad.arn
      }
      Action = "sts:AssumeRoleWithSAML"
      Condition = {
        StringEquals = {
          "SAML:aud" = "https://signin.aws.amazon.com/saml"
        }
      }
    }]
  })
}
```

### Network Security

```hcl
# Security groups with cloud-specific CIDR allowances
resource "aws_security_group" "hybrid" {
  name        = "hybrid-access"
  description = "Allow traffic from hybrid network"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [
      "10.0.0.0/8",      # On-prem
      "172.16.0.0/12",   # Azure VNet
      "192.168.0.0/16",  # GCP VPC
    ]
  }
}
```

## Migration Strategy

### Migration Phases

```
Phase 1: Assess
├── Inventory applications
├── Analyze dependencies
├── Calculate TCO
└── Identify migration approach

Phase 2: Pilot
├── Select low-risk workloads
├── Migrate and validate
├── Document lessons learned
└── Refine approach

Phase 3: Scale
├── Migrate in waves
├── Parallel run period
├── Cutover
└── Decommission legacy

Phase 4: Optimize
├── Right-size resources
├── Implement automation
├── Optimize costs
└── Continuous improvement
```

## Output Requirements

1. **Clear workload placement**: Why each workload is where
2. **Connectivity design**: How environments communicate
3. **Security model**: Identity, network, data protection
4. **Cost visibility**: Tagging and allocation strategy

## Anti-Patterns

- **Don't cloud-wash**: Lift-and-shift without optimization
- **Don't ignore egress costs**: Can be significant
- **Don't create silos**: Unified operations across clouds
- **Don't skip governance**: Consistent policies everywhere
