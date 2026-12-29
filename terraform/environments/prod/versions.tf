terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.75"
    }
  }

  # Uncomment after bootstrapping your S3 state bucket and DynamoDB lock table:
  # backend "s3" {
  #   bucket         = "cloudops-tfstate-prod"
  #   key            = "platform/terraform.tfstate"
  #   region         = "ap-south-1"
  #   dynamodb_table = "cloudops-tf-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region
}
