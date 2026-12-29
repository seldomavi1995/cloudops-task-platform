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
  single_nat_gateway = false
  tags               = local.common_tags
}

module "ecr" {
  source      = "../../modules/ecr"
  name_prefix = local.name_prefix
  tags        = local.common_tags
}

module "eks" {
  source         = "../../modules/eks"
  cluster_name   = "${local.name_prefix}-eks"
  subnet_ids     = module.vpc.private_subnet_ids
  instance_types = ["t3.large"]
  desired_size   = 3
  min_size       = 3
  max_size       = 8
  tags           = local.common_tags
}

module "data" {
  source              = "../../modules/data"
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  subnet_ids          = module.vpc.data_subnet_ids
  allowed_cidr_blocks = [module.vpc.vpc_cidr]
  db_instance_class   = "db.t4g.small"
  redis_node_type     = "cache.t4g.small"
  db_password         = var.db_password
  multi_az            = true
  tags                = local.common_tags
}
