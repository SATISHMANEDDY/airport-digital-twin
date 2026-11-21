terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}
variable "region" { default = "ap-south-1" }
variable "subnet_id" { type = string }
variable "ami_id" {
  type        = string
  description = "Approved x86_64 Amazon Linux 2023 AMI with SSM Agent"
}
provider "aws" { region = var.region }
data "aws_subnet" "public" { id = var.subnet_id }
resource "aws_security_group" "web" {
  name_prefix = "aerotwin-"
  vpc_id      = data.aws_subnet.public.vpc_id
  dynamic "ingress" {
    for_each = toset([80, 443])
    content {
      from_port   = ingress.value
      to_port     = ingress.value
      protocol    = "tcp"
      cidr_blocks = ["0.0.0.0/0"]
    }
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
resource "aws_s3_bucket" "artifacts" { bucket_prefix = "aerotwin-lab-" }
resource "aws_s3_bucket_public_access_block" "private" {
  bucket                  = aws_s3_bucket.artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_cloudwatch_log_group" "api" {
  name_prefix       = "/aerotwin/api-"
  retention_in_days = 7
}
resource "aws_iam_role" "host" {
  name_prefix        = "aerotwin-"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.host.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}
resource "aws_iam_role_policy" "app" {
  role = aws_iam_role.host.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"], Resource = ["${aws_cloudwatch_log_group.api.arn}:*"] },
    { Effect = "Allow", Action = ["s3:GetObject"], Resource = ["${aws_s3_bucket.artifacts.arn}/release/*"] },
    { Effect = "Allow", Action = ["s3:PutObject"], Resource = ["${aws_s3_bucket.artifacts.arn}/reports/*"] }
  ] })
}
resource "aws_iam_instance_profile" "host" { role = aws_iam_role.host.name }
resource "aws_instance" "app" {
  ami                         = var.ami_id
  instance_type               = "t3.medium"
  subnet_id                   = var.subnet_id
  vpc_security_group_ids      = [aws_security_group.web.id]
  associate_public_ip_address = true
  iam_instance_profile        = aws_iam_instance_profile.host.name
  metadata_options { http_tokens = "required" }
  root_block_device {
    volume_type = "gp3"
    volume_size = 24
    encrypted   = true
  }
  credit_specification { cpu_credits = "standard" }
  tags = { Name = "aerotwin-academic-demo" }
}
output "address" { value = aws_instance.app.public_ip }
output "bucket" { value = aws_s3_bucket.artifacts.id }
output "log_group" { value = aws_cloudwatch_log_group.api.name }
output "instance_id" { value = aws_instance.app.id }
