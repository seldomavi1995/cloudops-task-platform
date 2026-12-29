{{- define "cloudops.fullname" -}}
{{- printf "%s-%s" .Release.Name .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "cloudops.labels" -}}
app.kubernetes.io/part-of: cloudops-platform
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
environment: {{ .Values.environment }}
{{- end -}}

{{- define "cloudops.postgresHost" -}}
{{- if .Values.postgres.enabled -}}
{{ include "cloudops.fullname" . }}-postgres
{{- else -}}
{{ .Values.postgres.externalHost }}
{{- end -}}
{{- end -}}

{{- define "cloudops.redisUrl" -}}
{{- if .Values.redis.enabled -}}
redis://{{ include "cloudops.fullname" . }}-redis:6379/0
{{- else -}}
{{ .Values.redis.externalUrl }}
{{- end -}}
{{- end -}}
