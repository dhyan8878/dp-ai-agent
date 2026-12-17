import truststore
truststore.inject_into_ssl()

import os
import ssl
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from cryptography import x509
from dp_ai_agent.logger import get_logger

logger = get_logger("__name__")

load_dotenv(Path(".env"))

uri = os.getenv("NEO4J_URI")
if not uri:
    raise ValueError("NEO4J_URI not found")

host = urlparse(uri).hostname

def inspect_certificate(host, port):
    logger.info("Checking:%s:%d", host,port)

    # Diagnostic only: inspect the certificate without trusting it.
    context = ssl._create_unverified_context()

    try:
        with ssl.create_connection((host, port), timeout=15) as sock:
            with context.wrap_socket(sock, server_hostname=host) as secure:
                der = secure.getpeercert(binary_form=True)
                cert = x509.load_der_x509_certificate(der)

                logger.info("Subject:", cert.subject.rfc4514_string())
                logger.info("Issuer :", cert.issuer.rfc4514_string())
                logger.info("TLS    :", secure.version())

    except Exception as exc:
        logger.exception("ERRROR",repr(exc))

inspect_certificate(host, 7687)
inspect_certificate("www.google.com", 443)
