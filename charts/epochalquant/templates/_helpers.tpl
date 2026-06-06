{{/*
Common helpers for the EpochalQuant single-tenant chart.
*/}}

{{/* Namespace == tenant id. We render into .Release.Namespace but key resources
     off the tenant id so names are stable regardless of release name. */}}
{{- define "eq.namespace" -}}
{{- .Values.tenant.id -}}
{{- end -}}

{{- define "eq.labels" -}}
app.kubernetes.io/part-of: epochalquant
app.kubernetes.io/managed-by: {{ .Release.Service }}
epochalquant.io/tenant: {{ .Values.tenant.id | quote }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" }}
{{- end -}}

{{/* Per-component selector labels. Pass a dict {root, component}. */}}
{{- define "eq.selectorLabels" -}}
app: {{ printf "epochalquant-%s" .component }}
{{- end -}}

{{/* Fully-qualified image ref for a service. Pass a dict {root, service}. */}}
{{- define "eq.image" -}}
{{- $r := .root.Values.image -}}
{{- printf "%s/epochalquant-%s:%s" $r.registry .service $r.tag -}}
{{- end -}}

{{/* Remote Secrets Manager key path for a given key name. */}}
{{- define "eq.remoteKey" -}}
{{- printf "%s/%s/%s" .root.Values.externalSecrets.remotePrefix .root.Values.tenant.id .key -}}
{{- end -}}

{{/* Postgres host: managed endpoint, or the in-cluster Service. */}}
{{- define "eq.postgresHost" -}}
{{- if eq .Values.data.postgres "rds" -}}
{{ required "endpoints.postgresHost required when data.postgres=rds" .Values.endpoints.postgresHost }}
{{- else -}}
postgres
{{- end -}}
{{- end -}}

{{/* Cache (evictable Valkey) host. */}}
{{- define "eq.cacheHost" -}}
{{- if eq .Values.data.cache "elasticache" -}}
{{ required "endpoints.cacheHost required when data.cache=elasticache" .Values.endpoints.cacheHost }}
{{- else -}}
valkey
{{- end -}}
{{- end -}}
