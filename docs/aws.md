# AWS lab operator guide

## Before any deployment

Default to Kind. Review the [EC2 Free Tier table](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html), [plan terms](https://aws.amazon.com/free/) and Billing credits for the actual account. Accounts opened before 15 July 2025 had a 12-month EC2 allowance on selected micro sizes. By December 2026 that introductory year has elapsed. New customers may receive up to $200 in credits and a Free Plan for up to six months or credit exhaustion. Check remaining balance, expiry, services and account restrictions directly. A paid plan can incur charges beyond credits. Never upgrade for this lab. If any doubt remains, stay local.

The default example uses Linux in us-east-1. AWS lists t3.small under newer EC2 eligibility. The [K3s server minimum](https://docs.k3s.io/installation/requirements) is two cores and 2 GB before application overhead. The small size leaves very little headroom and may OOM. Disable metrics first. Do not scale up automatically. t3.medium is an explicit paid-size alternative only with reviewed coverage. Verify current AZ offerings, AMI eligibility, SSM support and rates via the account and [AWS Calculator](https://calculator.aws/) before approving.

| Gross illustrative list rates | 730 hours USD |
|---|---:|
| [T3 small](https://aws.amazon.com/ec2/instance-types/t3/) at 0.0208/hour, standard CPU credits | 15.184 |
| [gp3](https://aws.amazon.com/ebs/pricing/) 12 GB at 0.08/GB-month | 0.96 |
| [Auto-assigned IPv4](https://aws.amazon.com/vpc/pricing/) at 0.005/hour | 3.65 |
| Internet gateway, subnet, same-node traffic | 0 |
| [Outbound internet](https://aws.amazon.com/ec2/pricing/on-demand/) assuming unused shared 100 GB monthly allowance | 0 |
| Total before credits and tax | 19.794 |

These are planning inputs, not an account quote. HOURS=4 make aws-cost-estimate prorates storage assuming immediate destruction. Override HOURLY, GP3, BILLABLE_GB and PER_GB for actual rates. The initial overage assumption is $0.09/GB. Idle IPv4, retained EBS, snapshots, remote state, object versions, requests, transfer, logging, cross-AZ moves, compute credit surcharges on unlimited instances and optional services can cost money. No NAT, load balancer, EIP, RDS or EKS. Standard CPU credits can cause throttling. Set TF_VAR_email for an optional account-wide [budget](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) at $1 monthly with actual cost alert above 50% excluding credits and refunds. Verify support and delivery. Alerts lag and cannot cap spending. Expiration is a tag. Set a separate reminder and destroy promptly.

## HTTPS allowlist

Before planning or deploying, set TF_VAR_https_cidrs to a JSON array of reviewed, canonical IPv4 network strings. Set the same JSON in the aws-reviewed environment variable HTTPS_CIDRS for Actions. The module accepts up to 60 networks, each /16 or narrower. An empty list blocks creation and updates. Destroy does not require rebuilding the list.

Include the regional [SSM and message endpoints](https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-create-vpc.html), GitHub release assets, GHCR, Docker Hub, registry authentication and blob delivery hosts, and any enabled chart sources. Check the complete redirect paths and regional DNS answers. [Security groups](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html) filter IPs and ports. They cannot track hostnames or distinguish tenants on shared IPs. Addresses may rotate or differ from workstation DNS. Recheck before bootstrap, image changes and session use. If access breaks, review updated ranges and apply the security group change from the workstation with approval. If you cannot maintain a narrow allowlist, stay local. The internet gateway route alone grants no security group permission.

## Operator sequence

Use temporary CLI credentials, AWS CLI v2, Python 3.11+, Terraform 1.12.2 and a dedicated account. Secure the workstation and state with disk encryption. Never share plans, state or session output. Export ACCOUNT, AWS_REGION, TF_VAR_owner, TF_VAR_expires (future RFC3339), optional TF_VAR_instance_type and TF_VAR_email. Run make aws-plan for STS, eligibility, public compute rates and Terraform review. Treat absent prices or unsupported services as a stop. Check tags and output before continuing. Provider defaults cover taggable Terraform resources, including explicit volume tags. AWS-created defaults, implicit interfaces and associations may lack tags. Audit by VPC ID too.

Only after explicit cost and deployment approval set COST_REVIEWED=yes and CONFIRM=deploy/ACCOUNT/REGION/CONTEXT with exact observed values, then make aws-deploy. The command replans, blocks deletions and applies. Do not change inputs after review. Local kubectl context is an operator cross-check only. Terraform does not use it. Record the instance and VPC IDs. Wait for cloud-init and SSM registration. No inbound ports are allowed. Use aws ssm start-session --target INSTANCE. If SSM fails check role propagation, agent, HTTPS and DNS, then destroy from the workstation if inaccessible. No SSH fallback.

Inside an approved session become root, verify cloud-init status --wait and journalctl -u k3s, install a verified Helm v3 binary and unpack the reviewed public repository commit. Export ACCOUNT, AWS_REGION, INSTANCE, IMAGE (public GHCR path with 40-character commit tag) and CONFIRM=install/INSTANCE/default. Run bash kubernetes/aws/install. IMDSv2 identity and local K3s context must match. Generate fresh secrets here. METRICS=0 omits slim Prometheus. The default scrapes API and worker, evaluates rules locally and has no notification receiver. Adjust retention in kubernetes/aws/metrics.yaml. EXTENDED=1 selects the operator stack with independent GRAFANA=true, ARGO=1, LOGS=1 and TRACE=1 switches. Reserve it for confirmed spare capacity. Install on a fresh node to avoid parallel collectors. Test internally with curl -H 'Host: tickets.internal' http://127.0.0.1/api/tickets or a loopback port forward. Do all load testing locally.

## Destruction and state

Back up first. Check account, context, region and terraform -chdir=terraform/environments/aws state list. Review terraform -chdir=terraform/environments/aws plan -destroy. With separate deletion approval use CONFIRM=destroy/ACCOUNT/REGION/CONTEXT make aws-destroy. Confirm empty state and inspect reported tagged resources. After propagation repeat EC2, tagging, IAM role/profile, budget and Billing checks. Verify terminated instance and deleted volumes by recorded IDs. Independently retained state and backups need separate retention review. Do not delete unrelated resources.

For optional remote state use an already approved private encrypted versioned bucket in us-east-1. Copy backend.example to backend.local.tf, replace bucket and run terraform init -migrate-state in the environment directory. Verify serial and resources before retiring local copies. Restrict object read/write to the state key and lock, delete only the lock and prefix-limit list access. Do not mix local and remote state.

For Actions require reviewers, prevent self-review and restrict aws-reviewed to main **before** assigning a role. Trust only GitHub OIDC audience sts.amazonaws.com and subject repo:OWNER/REPO:environment:aws-reviewed. Restrict provisioning to the lab region, project tags and named roles, require an IAM permission boundary where applicable, limit PassRole to the EC2 profile, and grant state, public pricing, describe and optional budget access only as needed. Supply environment variables named in cloud.yml and BUDGET_EMAIL secret. Dispatch plan first. Hosted runner context is normally none. Actions cannot enforce reviewer settings in the repository itself.
