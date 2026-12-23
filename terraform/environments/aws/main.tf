terraform {
  required_version = "~> 1.12.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.10.0"
    }
  }
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "account" {
  type = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.account))
    error_message = "Expected AWS account ID."
  }
}

variable "owner" {
  type = string
  validation {
    condition     = length(trimspace(var.owner)) > 0
    error_message = "Provide a resource owner."
  }
}

variable "expires" {
  type = string
  validation {
    condition     = can(formatdate("YYYY", var.expires))
    error_message = "Supply RFC3339 expiration."
  }
}

variable "instance_type" {
  type    = string
  default = "t3.small"
  validation {
    condition     = contains(["t3.small", "t3.medium"], var.instance_type)
    error_message = "Only tested architecture family and K3s minimum sizes are allowed."
  }
}

variable "https_cidrs" {
  description = "Reviewed IPv4 destinations for HTTPS. Empty only for teardown."
  type        = set(string)
  default     = []
}

variable "email" {
  type    = string
  default = ""
}

provider "aws" {
  region              = var.region
  allowed_account_ids = [var.account]
  default_tags {
    tags = local.tags
  }
}

locals {
  tags = {
    Project     = "aws-sre-platform"
    Environment = "aws"
    Owner       = var.owner
    Expires     = var.expires
  }
}

module "node" {
  source        = "../../modules/node"
  instance_type = var.instance_type
  https_cidrs   = var.https_cidrs
  tags          = local.tags
  name          = "sre-lab-${var.region}"
}

resource "aws_budgets_budget" "lab" {
  count        = var.email == "" ? 0 : 1
  name         = "sre-lab-${var.region}"
  budget_type  = "COST"
  limit_amount = "1"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  cost_types {
    include_credit = false
    include_refund = false
  }
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 50
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.email]
  }
}

output "instance_id" {
  value = module.node.id
}

output "vpc_id" {
  value = module.node.vpc_id
}
