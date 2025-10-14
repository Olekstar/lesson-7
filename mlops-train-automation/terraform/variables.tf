variable "aws_region" {
  description = "AWS регіон для розгортання ресурсів"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Середовище (dev, staging, production)"
  type        = string
  default     = "production"
}

variable "project_name" {
  description = "Назва проекту"
  type        = string
  default     = "mlops-train-automation"
}

# Outputs
output "validate_lambda_arn" {
  description = "ARN Lambda функції для валідації"
  value       = aws_lambda_function.validate_function.arn
}

output "log_metrics_lambda_arn" {
  description = "ARN Lambda функції для логування метрик"
  value       = aws_lambda_function.log_metrics_function.arn
}

output "step_function_arn" {
  description = "ARN Step Function пайплайну"
  value       = aws_sfn_state_machine.mlops_pipeline.arn
}

output "step_function_name" {
  description = "Назва Step Function"
  value       = aws_sfn_state_machine.mlops_pipeline.name
}

output "lambda_role_arn" {
  description = "ARN IAM ролі для Lambda функцій"
  value       = aws_iam_role.lambda_role.arn
}

output "step_function_role_arn" {
  description = "ARN IAM ролі для Step Function"
  value       = aws_iam_role.step_function_role.arn
}
