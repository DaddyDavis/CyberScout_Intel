# SEC 380 - Cloud Computing Security Warmup

## NIST 5-4-3 Cloud Model (SP 800-145)
- **5 Essential Characteristics**: On-demand self-service, broad network access, resource pooling, rapid elasticity, measured service.
- **IaaS (Infrastructure as a Service)**: Provider manages physical hardware and hypervisor; customer manages OS, apps, data, and firewall rules.
- **PaaS (Platform as a Service)**: Provider manages hardware, OS, and runtime; customer manages apps, data, and access configs.
- **SaaS (Software as a Service)**: Provider runs the entire app; customer manages user accounts, permissions, and their own data.
- **Public Cloud**: Shared multi-tenant infrastructure operated by a third-party provider over the internet.
- **Private Cloud**: Dedicated infrastructure for a single organization, hosted on-prem or off-prem.
- **Hybrid Cloud**: Combines private and public clouds connected by portable data and application orchestration.
- **Community Cloud**: Shared infrastructure tailored for organizations with common compliance or mission needs.

## Shared Responsibility & IAM
- **Shared Responsibility Model**: Defines security obligations split between the Cloud Service Provider (security OF the cloud) and customer (security IN the cloud).
- **Customer Responsibility (Always)**: Data classification, user identities, endpoints, MFA, and least-privilege IAM policies.
- **IAM (Identity & Access Management)**: Centralized control of who can authenticate and what actions they can perform on cloud resources.
- **RBAC vs ABAC**: RBAC grants access by job role; ABAC grants access dynamically using attributes (tag, IP, time, department).
- **Federation (SAML / OIDC / OAuth 2.0)**: Letting users sign in across cloud apps using a single trusted Identity Provider (SSO).
- **Zero Trust (NIST 800-207)**: Never trust implicitly based on network location; verify every request, enforce least privilege, assume breach.
- **IAM Misconfig Risk**: Overly permissive wildcard policies (like Action:* Resource:*) are a top cause of cloud breaches.

## Data, Network & Operations
- **Encryption at Rest**: Protecting stored data (disks, buckets, databases) using managed keys (AES-256 + KMS).
- **Encryption in Transit**: Protecting data moving over networks using TLS 1.2/1.3.
- **KMS (Key Management Service)**: Managed service for generating, rotating, auditing, and revoking cryptographic keys.
- **Public Storage Bucket Leak**: Leaving object storage (S3/Blob) open to anonymous read/write; #1 classic cloud mistake.
- **Instance Metadata Service (IMDSv2)**: Token-protected endpoint VMs use for temporary credentials; stops many SSRF steals.
- **Security Group vs NACL**: Security groups are stateful instance firewalls; NACLs are stateless subnet-level filters.
- **CloudTrail / Audit Logs**: Immutable record of every API call made in the cloud (who did what, when, and from where).
- **CSPM (Cloud Security Posture Mgmt)**: Automated scanning for cloud misconfigurations, public buckets, and drift.
- **Multi-Tenancy Risk**: Risks from sharing physical hardware with other customers (hypervisor escape, noisy neighbors, data remnant).
- **NIST SP 800-144 & 800-210**: Guidelines for public cloud security/privacy (800-144) and cloud access control (800-210).
