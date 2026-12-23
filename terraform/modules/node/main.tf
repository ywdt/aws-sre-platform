terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.10.0"
    }
  }
}

variable "instance_type" { type = string }
variable "name" { type = string }
variable "tags" { type = map(string) }

variable "https_cidrs" {
  type     = set(string)
  nullable = false
  validation {
    condition = length(var.https_cidrs) <= 60 && alltrue([
      for cidr in var.https_cidrs :
      try(cidrnetmask(cidr) != "" && cidrsubnet(cidr, 0, 0) == cidr && tonumber(split("/", cidr)[1]) >= 16, false)
    ])
    error_message = "Use at most 60 canonical IPv4 networks with prefixes /16 through /32."
  }
}

data "aws_ssm_parameter" "ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

data "aws_ec2_instance_type_offerings" "zones" {
  location_type = "availability-zone"
  filter {
    name   = "instance-type"
    values = [var.instance_type]
  }
}

resource "aws_vpc" "lab" {
  cidr_block           = "10.74.0.0/16"
  enable_dns_hostnames = true
}

resource "aws_subnet" "lab" {
  vpc_id            = aws_vpc.lab.id
  cidr_block        = "10.74.1.0/24"
  availability_zone = sort(data.aws_ec2_instance_type_offerings.zones.locations)[0]
}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
}

resource "aws_route_table" "lab" {
  vpc_id = aws_vpc.lab.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.lab.id
  }
}

resource "aws_route_table_association" "lab" {
  subnet_id      = aws_subnet.lab.id
  route_table_id = aws_route_table.lab.id
}

resource "aws_security_group" "lab" {
  name   = var.name
  vpc_id = aws_vpc.lab.id
  egress {
    description = "HTTPS package, registry and SSM access"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = var.https_cidrs
  }
  lifecycle {
    precondition {
      condition     = length(var.https_cidrs) > 0
      error_message = "Set TF_VAR_https_cidrs to reviewed SSM, bootstrap and image registry IPv4 destinations."
    }
  }
}

resource "aws_iam_role" "lab" {
  name = var.name
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "session" {
  role = aws_iam_role.lab.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["ssm:UpdateInstanceInformation", "ssmmessages:CreateControlChannel", "ssmmessages:CreateDataChannel", "ssmmessages:OpenControlChannel", "ssmmessages:OpenDataChannel"]
      Resource = "*"
    }]
  })
}

resource "aws_iam_instance_profile" "lab" {
  name = var.name
  role = aws_iam_role.lab.name
}

resource "aws_instance" "lab" {
  depends_on                  = [aws_route_table_association.lab, aws_iam_role_policy.session]
  ami                         = data.aws_ssm_parameter.ami.value
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.lab.id
  associate_public_ip_address = true
  vpc_security_group_ids      = [aws_security_group.lab.id]
  iam_instance_profile        = aws_iam_instance_profile.lab.name
  user_data                   = file("${path.module}/bootstrap.sh")
  user_data_replace_on_change = true
  volume_tags                 = var.tags
  credit_specification {
    cpu_credits = "standard"
  }
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    volume_type           = "gp3"
    volume_size           = 12
    encrypted             = true
    delete_on_termination = true
  }
  lifecycle {
    ignore_changes = [ami]
  }
}

output "id" {
  value = aws_instance.lab.id
}

output "vpc_id" {
  value = aws_vpc.lab.id
}
