.PHONY: plan apply dns

plan: dns
	terraform workspace select $(ENV)
	terraform plan -var-file=env/$(ENV).tfvars

apply: dns
	terraform workspace select $(ENV)
	terraform apply -var-file=env/$(ENV).tfvars

dns:
	python3 scripts/render-dns.py
