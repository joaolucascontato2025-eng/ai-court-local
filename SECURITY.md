# Security and privacy

Experimental software; not suitable for autonomous high-stakes decisions. Treat input and model output as untrusted. Prompt separation does not prevent prompt injection or correlated errors. The engine does not execute model output. Loopback HTTP uses no proxy or redirect. Verify that your Ollama process and model remain local; another process can impersonate that endpoint. No model attestation or security audit is implemented.

Reports contain raw prompts and evidence. Keep them private. The hash chain is not a signature; anchor its head independently.

Report security issues privately through GitHub private vulnerability reporting when enabled. Do not disclose confidential data or exploit details in public issues.
