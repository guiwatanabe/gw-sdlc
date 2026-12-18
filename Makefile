.PHONY: validate
validate:
	python3 -m unittest discover -s tests
	claude plugin validate .
