# Optional AWS deployment

**Status: prepared locally. AWS provisioning requires the owner's explicit approval.** One EC2 host runs Caddy, Next.js, FastAPI and PostgreSQL. A private S3 bucket stores authorized release artifacts/reports. CloudWatch receives API container logs. SSM provides shell access without an inbound SSH port. RDS, NAT gateways, load balancers and IoT services are omitted from this small demo.

## Budget before approval

Example Mumbai Linux on-demand t3.medium at $0.0448/hour and one public IPv4 at $0.005/hour: 10 host hours cost about $0.50 for those two items; 730 hours cost about $36.35. Separately budget roughly $2–4/month for 24 GiB gp3 as a planning allowance. Add retained volumes, snapshot storage, S3 requests/storage, CloudWatch ingestion, DNS/domain, data transfer and applicable taxes. Credits and free tier eligibility vary. Verify your own region/account prices in AWS Pricing Calculator before approving. Use standard CPU credits to limit burst charges. Stopping an instance retains storage charges. An auto-assigned public IP may change after a stop/start.

Price references: [regional instance listing](https://skudex.io/compute/aws/t3.medium), [AWS IPv4 pricing](https://aws.amazon.com/vpc/pricing/), [EBS](https://aws.amazon.com/ebs/pricing/), [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/).

## Prepare without creating resources

Use an authenticated AWS CLI profile only after choosing your account. Select a public subnet with Internet Gateway routing and an approved Amazon Linux 2023 x86_64 AMI with SSM Agent. Own a DNS hostname for HTTPS. From infrastructure/terraform:

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan -var="subnet_id=$SUBNET_ID" -var="ami_id=$AMI_ID" -out=lab.tfplan
```

Review every resource and the cost with the account owner. After separate approval only, run `terraform apply lab.tfplan`. Record the instance ID, address, bucket and log group using `terraform output`. Create a DNS A record for the hostname to that address. The group permits public TCP 80/443. Databases and application ports stay private to the host.

## Install the release on the approved host

Upload the project ZIP to `s3://BUCKET/release/AeroTwin-AI.zip` using an authorized account. Connect to EC2 with Session Manager. In a root shell:

```bash
dnf install -y docker unzip
systemctl enable --now docker
docker compose version
```

If Compose v2 is absent, install the official Linux x86_64 Docker Compose CLI plugin following the [Docker plugin guide](https://docs.docker.com/compose/install/linux/), then repeat the version check. Use the [AWS Docker installation guide](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-docker.html) for host variations.

```bash
mkdir -p /opt/aerotwin/releases/v1
cd /opt/aerotwin/releases/v1
aws s3 cp "s3://$BUCKET/release/AeroTwin-AI.zip" release.zip
unzip -q release.zip
cd aerotwin-ai
python3 scripts/setup_env.py
chmod 600 .env
```

Edit .env. Set DOMAIN to your DNS hostname, UI_ORIGIN and NEXT_PUBLIC_API_URL to its full https:// origin, LOG_GROUP to Terraform's log group, and AWS_REGION to the selected region. Preserve the generated private passwords. Set a separate, strong administrator passphrase. The frontend reads the API URL at build time. Run:

```bash
bash scripts/cloud_start.sh
curl --fail "https://$DOMAIN/api/health"
```

For the curl command, set the shell variable DOMAIN to the same hostname as .env. Verify HTTPS from a second device, sign in, start/pause and inspect the WebSocket in browser DevTools. Check the actual CloudWatch log group and confirm an API request reached it. A green local test does not establish cloud reachability. On a 4 GiB host, build components sequentially or build versioned images on another machine if memory becomes tight. Distribute the evaluated model with the release; S3 can also receive exported reports.

## Backup, rollback and teardown

Before changing a release, pause the simulation and create a PostgreSQL backup on the host. Keep the old release and .env in private storage.

```bash
docker compose -p aerotwin exec -T db pg_dump -U twin -d twin -Fc > before-upgrade.dump
```

For a compatible rollback, enter the previous release directory, reuse the private .env, and run its cloud_start.sh with the same Compose project name. For an incompatible schema, restore the backup to a separate empty database and test the old release there first. Verify health, sign-in and last saved revision before switching traffic. Preserve the original database until the restored copy is checked.

For approved teardown, export any required data, remove the DNS record, stop the stack with `docker compose -p aerotwin -f docker-compose.yml -f infrastructure/cloud-compose.yml down`, and empty the release bucket only after preserving wanted objects. Review `terraform plan -destroy`, then run `terraform destroy` with the same variables. Deleting EC2 deletes its root volume and local database. Check EC2, EBS, S3, CloudWatch and billing for retained resources.
