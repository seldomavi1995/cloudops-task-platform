output "vpc_id" {
  value = module.vpc.vpc_id
}

output "ecr_repositories" {
  value = module.ecr.repository_urls
}

output "eks_cluster_name" {
  value = module.eks.cluster_name
}

output "rds_endpoint" {
  value = module.data.rds_endpoint
}

output "redis_endpoint" {
  value = module.data.redis_primary_endpoint
}
