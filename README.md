# Streamlit + PostgreSQL Deployment on AWS EC2 with Ansible

Automated two-tier cloud deployment using **Ansible** on **WSL (Ubuntu)** to provision two AWS EC2 instances (`t3.micro` running Ubuntu 24.04 LTS) and deploy a Python **Streamlit** web application backed by a dedicated **PostgreSQL 16** database server.

## Architecture

* **Provisioning (`provisions.yml`)**: Runs locally via `amazon.aws` to create an EC2 key pair, isolated security groups, two `t3.micro` Ubuntu 24.04 instances, and an auto-generated `inventory.ini`.
* **Database Tier (`[db]`)**: Runs PostgreSQL 16 configured to accept `scram-sha-256` authenticated connections on port `5432` strictly from the web tier's security group within the VPC private subnet (`172.31.0.0/16`).
* **Application Tier (`[app]`)**: Runs the Streamlit application inside an isolated Python virtual environment managed as a `systemd` background service (`streamlit.service`) on port `8501`, connecting to PostgreSQL over AWS's private network.

## Project Structure

```text
.
├── ansible.cfg          # Default inventory, remote_tmp path, and SSH pipelining
├── deploy.yml           # Idempotent playbook for PostgreSQL & Streamlit setup
├── provisions.yml       # AWS infrastructure provisioning playbook
├── .gitignore           # Excludes *.pem keys and dynamic inventory.ini
└── files/
    ├── app.py           # Streamlit frontend + psycopg2 PostgreSQL client
    └── requirements.txt # Python dependencies (streamlit, psycopg2-binary)
```

## Prerequisites

1. WSL (Ubuntu/Debian) with Ansible installed via pipx alongside boto3 and botocore:
```bash
pipx install --include-deps ansible
pipx inject ansible boto3 botocore
```

2. Ansible Galaxy Collections:
```bash
ansible-galaxy collection install amazon.aws community.postgresql
```

3. AWS CLI configured with appropriate IAM permissions (`ap-southeast-2` default region)


## Usage

1. Provision AWS Infrastructure

* Launches both t3.micro instances, saves streamlit-devops-key.pem (0400), and generates inventory.ini:
```bash
ansible-playbook provisions.yml
```

2. Configure PostgreSQL & Deploy Streamlit

* Installs dependencies, configures database users/privileges, and starts streamlit.service:
```bash
ansible-playbook deploy.yml
```

* Once complete, access the live application in your browser at:
```text
http://<STREAMLIT_PUBLIC_IP>:8501
```

## Security & Best Practices Included

* Network Isolation: Port `5432` on the database security group only accepts traffic originating from `streamlit-web-sg`, and application traffic routes over private VPC IPs.
* Privilege Escalation: Uses acl and a centralized `remote_tmp` (`/tmp/.ansible-${USER}/tmp`) in `ansible.cfg` for clean, warning-free execution across root and postgres users.
* Idempotency: Re-running `provisions.yml` or `deploy.yml` safely verifies existing state without duplicating AWS resources or overwriting data.
