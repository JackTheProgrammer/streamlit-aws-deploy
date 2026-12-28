# Streamlit + PostgreSQL Deployment on AWS EC2 with Ansible

Automated two-tier cloud infrastructure provisioning and application deployment using **Ansible** on **WSL2 (Ubuntu)** and **AWS EC2**.

The project provisions two `t3.micro` EC2 instances running Ubuntu 24.04 LTS in AWS `ap-southeast-2` (Sydney), establishing separate application and database tiers for a Python **Streamlit** application backed by **PostgreSQL 16**.

Infrastructure provisioning, application configuration, and teardown are managed through separate Ansible playbooks.

## Architecture

### Infrastructure Provisioning

**`provisions.yml`**

Runs locally through Ansible using the `amazon.aws` collection to:

- Discover the latest official Ubuntu 24.04 LTS AMI.
- Create an EC2 SSH key pair.
- Save the private key locally with restricted permissions (`0400`).
- Create separate application and database security groups.
- Launch two `t3.micro` EC2 instances.
- Generate a dynamic Ansible inventory (`inventory.ini`).
- Wait until SSH becomes available on both instances.

### Database Tier — PostgreSQL

**Inventory group: `[db]`**

- Dedicated Ubuntu 24.04 EC2 instance.
- PostgreSQL 16 and PostgreSQL client dependencies.
- Application database: `appdb`.
- Application database user: `appuser`.
- SCRAM-SHA-256 password authentication.
- PostgreSQL listens on network interfaces to accept application-tier connections.
- Database security group permits PostgreSQL traffic on port `5432` from the application security group.

### Application Tier — Streamlit

**Inventory group: `[app]`**

- Dedicated Ubuntu 24.04 EC2 instance.
- Python virtual environment.
- Application dependencies installed from `requirements.txt`.
- Application deployed under `/opt/streamlit-app`.
- Streamlit managed through a `systemd` service (`streamlit.service`).
- Application listens on port `8501`.
- Connects to PostgreSQL through the database instance's private IP address.

### Network Communication

The application communicates with PostgreSQL through the VPC's private network rather than using the database's public IP address.

| Component | Port | Access |
|---|---:|---|
| SSH | 22 | Currently open to `0.0.0.0/0` |
| Streamlit | 8501 | Currently open to `0.0.0.0/0` |
| PostgreSQL | 5432 | Application security group only |

PostgreSQL host-based authentication is configured for the `172.31.0.0/16` private subnet.

## Project Structure

```text
streamlit-aws-deploy/
│
├── ansible.cfg
├── provisions.yml
├── deploy.yml
├── teardown.yml
├── README.md
├── .gitignore
│
├── files/
│   ├── app.py
│   └── requirements.txt
│
└── demo/
    └── streamlit_ansible_deployed.png
```

Generated files (not committed to Git):

```text
inventory.ini
streamlit-devops-key.pem
```

## Prerequisites

### 1. Local Environment

- Windows with WSL2.
- Ubuntu Linux.
- Ansible installed using `pipx`.
- AWS CLI.
- Python dependencies: `boto3` and `botocore`.

Install Ansible:

```bash
pipx install --include-deps ansible
pipx inject ansible boto3 botocore
```

### 2. Ansible Galaxy Collections

Install the required AWS and PostgreSQL collections:

```bash
ansible-galaxy collection install amazon.aws community.postgresql
```

### 3. AWS Authentication

AWS CLI must be configured with an IAM identity that has the necessary permissions.

This environment uses an MFA-enforced IAM policy for `devops-admin`.

AWS operations must therefore use an MFA-authenticated temporary STS session when required by the policy.

Verify the active identity:

```bash
aws sts get-caller-identity
```

Confirm the configured AWS region:

```bash
aws configure get region
```

Target region:

```text
ap-southeast-2
```

## Deployment Workflow

### 1. Provision AWS Infrastructure

Execute:

```bash
ansible-playbook provisions.yml
```

This playbook creates the AWS resources and generates:

- `streamlit-devops-key.pem`
- `inventory.ini`

The inventory contains the public IP addresses of both instances and the PostgreSQL server's private IP address.

### 2. Configure PostgreSQL and Deploy Streamlit

Execute:

```bash
ansible-playbook -i inventory.ini deploy.yml
```

The playbook executes two plays:

1. Configure PostgreSQL on the database instance.
2. Deploy the Streamlit application on the application instance.

### 3. Access the Streamlit Application

Once deployment completes successfully, access:

```text
http://<STREAMLIT_PUBLIC_IP>:8501
```

The application connects to PostgreSQL through the database instance's private IP.

### 4. Verify the Deployment

Check the Streamlit service:

```bash
ansible app -i inventory.ini -b -m ansible.builtin.command \
  -a "systemctl status streamlit"
```

Check PostgreSQL:

```bash
ansible db -i inventory.ini -b -m ansible.builtin.command \
  -a "systemctl status postgresql"
```

Check the application endpoint:

```bash
curl -I http://<STREAMLIT_PUBLIC_IP>:8501
```

## Infrastructure Teardown

**`teardown.yml`**

The teardown playbook removes the AWS infrastructure created by `provisions.yml`.

Execute:

```bash
ansible-playbook teardown.yml
```

The playbook performs the following operations:

1. Terminates the PostgreSQL and Streamlit EC2 instances.
2. Deletes the PostgreSQL security group.
3. Deletes the Streamlit security group.
4. Deletes the EC2 SSH key pair from AWS.
5. Removes the local private key and generated inventory file.

The teardown playbook helps avoid unnecessary AWS resource charges after completing a lab deployment.

Note: Verify residual EBS volumes, Elastic IP addresses, snapshots, and other resources separately. Successful execution of this playbook does not guarantee that every potentially billable AWS resource has been removed.

## Ansible Configuration

**`ansible.cfg`**

Centralizes Ansible execution settings, including:

- Default inventory configuration.
- Remote temporary-directory configuration.
- SSH pipelining.

The remote temporary directory is configured as:

```ini
remote_tmp = /tmp/.ansible-${USER}/tmp
```

ACL utilities (`acl`) are intended to support Ansible privilege escalation when switching between users such as `root` and `postgres`.

## Security Considerations

- **MFA enforcement:** AWS operations use MFA-authenticated temporary STS credentials.
- **Private database communication:** Application-to-database traffic uses the private VPC address.
- **Security group separation:** Application and database tiers have separate security groups.
- **PostgreSQL authentication:** SCRAM-SHA-256 is configured for database authentication.
- **SSH private key protection:** Generated `.pem` files use restrictive permissions and are excluded from Git.
- **Dynamic inventory protection:** Generated `inventory.ini` is excluded from Git.
- **Database credentials:** Database credentials should be managed through Ansible Vault rather than hardcoded in playbooks or systemd service definitions.
- **Network hardening:** SSH is currently open to `0.0.0.0/0` and should be restricted to trusted source IP addresses before production use.

## Git Exclusions

The `.gitignore` file excludes generated credentials and deployment-specific files:

```gitignore
*.pem
inventory.ini
```

Never commit private SSH keys, AWS temporary credentials, or plaintext database passwords.

## Current Project Status

| Component | Status |
|---|---|
| AWS authentication with MFA | Completed |
| Ubuntu 24.04 AMI discovery | Completed |
| EC2 key pair creation | Completed |
| Application security group | Completed |
| Database security group | Completed |
| PostgreSQL EC2 provisioning | Completed |
| Streamlit EC2 provisioning | Completed |
| Dynamic inventory generation | Completed |
| SSH connectivity checks | Completed |
| PostgreSQL package installation | Completed |
| PostgreSQL service startup | Completed |
| Database and user creation | Pending successful deployment |
| Streamlit application deployment | Pending successful deployment |
| Infrastructure teardown | Completed |

The initial application configuration attempt encountered an Ansible privilege-escalation temporary-file permission error when switching to the `postgres` user. This remains a configuration issue to resolve and verify before claiming a successful end-to-end application deployment.

---

**Project technologies:** AWS EC2 | Ubuntu 24.04 | Ansible | Python | Streamlit | PostgreSQL 16 | AWS CLI | WSL2

---

## Deployment Demo

![Streamlit Application Deployed on AWS EC2](demo/streamlit_ansible_deployed.png)
