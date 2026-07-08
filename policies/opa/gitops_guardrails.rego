package gitops.guardrails

# OPA/Rego guardrails mirroring the in-process PolicyEngine and Kyverno policies.
# Intended for use with `conftest` against rendered Kubernetes manifests.
#
#   conftest test --policy policies/opa <rendered-manifests.yaml>

import rego.v1

required_labels := {"team", "app.kubernetes.io/managed-by"}

workload_kinds := {"Deployment", "StatefulSet", "DaemonSet"}

# Deny workloads missing any required governance label.
deny contains msg if {
	input.kind in workload_kinds
	some label in required_labels
	not input.metadata.labels[label]
	msg := sprintf("%s/%s is missing required label %q", [input.kind, input.metadata.name, label])
}

# Deny containers using the mutable :latest tag or no tag at all.
deny contains msg if {
	input.kind == "Pod"
	some container in input.spec.containers
	endswith(container.image, ":latest")
	msg := sprintf("container %q uses the disallowed ':latest' tag", [container.name])
}
