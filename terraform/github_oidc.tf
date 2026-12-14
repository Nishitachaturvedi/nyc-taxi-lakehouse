###############################################################################
# github_oidc.tf — let GitHub Actions assume an AWS role via OIDC (P31), so CI/CD
# needs NO long-lived AWS keys (a big security + interview win). The role is
# restricted to YOUR repo via the token's `sub` claim.
###############################################################################

variable "github_repo" {
  description = "GitHub repo 'owner/name' allowed to assume the CI/CD role."
  type        = string
  default     = "Nishitachaturvedi/nyc-taxi-lakehouse" # set to your repo
}

# Fetch GitHub's OIDC TLS fingerprint (no hard-coded thumbprint).
data "tls_certificate" "github" {
  url = "https://token.actions.githubusercontent.com/.well-known/openid-configuration"
}

resource "aws_iam_openid_connect_provider" "github" {
  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = [data.tls_certificate.github.certificates[0].sha1_fingerprint]
}

resource "aws_iam_role" "github_actions" {
  name = "${var.project_name}-github-actions"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Federated = aws_iam_openid_connect_provider.github.arn }
      Action    = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = { "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com" }
        # Only this repo's workflows can assume the role.
        StringLike = { "token.actions.githubusercontent.com:sub" = "repo:${var.github_repo}:*" }
      }
    }]
  })
}

# Learning project: PowerUserAccess (broad but not admin). In production, scope to
# exactly what `terraform apply` for this project needs.
resource "aws_iam_role_policy_attachment" "github_actions" {
  role       = aws_iam_role.github_actions.name
  policy_arn = "arn:aws:iam::aws:policy/PowerUserAccess"
}

output "github_actions_role_arn" {
  description = "Set this as the AWS_ROLE_ARN secret/variable in GitHub Actions."
  value       = aws_iam_role.github_actions.arn
}
