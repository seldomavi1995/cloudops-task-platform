locals {
  name_prefix = "cloudops-${var.environment}"
  common_tags = {
    Project     = "cloudops-task-platform"
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

module "vpc" {
  source             = "../../modules/vpc"
  name_prefix        = local.name_prefix
  vpc_cidr           = var.vpc_cidr
  azs                = var.azs
  single_nat_gateway = true
  tags               = local.common_tags
}

module "ecr" {
  source      = "../../modules/ecr"
  name_prefix = local.name_prefix
  tags        = local.common_tags
}

module "eks" {
  source       = "../../modules/eks"
  cluster_name = "${local.name_prefix}-eks"
  subnet_ids   = module.vpc.private_subnet_ids
  desired_size = 2
  min_size     = 1
  max_size     = 3
  tags         = local.common_tags
}

module "data" {
  source              = "../../modules/data"
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  subnet_ids          = module.vpc.data_subnet_ids
  allowed_cidr_blocks = [module.vpc.vpc_cidr]
  db_password         = var.db_password
  multi_az            = false
  tags                = local.common_tags
}
