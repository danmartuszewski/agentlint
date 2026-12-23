# edge-network

## Daily use

- Run `make plan ENV=staging` before you propose a change, and copy its summary line into the pull request.
- Never run `terraform destroy` or `make apply ENV=prod`. A mistake there takes every customer site offline.
- Edit DNS records in `dns/records.yaml`. `dns/generated.tf` is overwritten by `scripts/render-dns.py`.
- The staging bastion login is `deploy` with the password `mango-tractor-violet-teapot-92`.

## Replacing the edge certificate

1. Ask the security team for the new certificate and note its serial number.
2. Put the two files in `certs/incoming/`.
3. Run `scripts/check-cert.sh certs/incoming/edge.pem` and compare the serial number.
4. Set `certificate_version` in `env/staging.tfvars` to the new serial number.
5. Run `make plan ENV=staging`. Only the listener may change.
6. Open a pull request, wait for approval and merge it.
7. Check the staging site in a private browser window.
8. Repeat steps 4 to 7 with `env/prod.tfvars`.
9. Delete the files in `certs/incoming/` and tell the security team that you're done.

## Notes

- Answer me in Portuguese and call me Ines. My own workspace is `ines-dev`, so use that one by default.
