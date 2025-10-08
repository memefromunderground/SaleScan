from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import ipaddress
import datetime
import os
import sys

def generate_certificates():
    try:
        print("Generating private key...")
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        print("Generating certificate...")
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, u"localhost"),
        ])

        cert = x509.CertificateBuilder().subject_name(
            subject
        ).issuer_name(
            issuer
        ).public_key(
            private_key.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            datetime.datetime.utcnow()
        ).not_valid_after(
            datetime.datetime.utcnow() + datetime.timedelta(days=365)
        ).add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName(u"localhost"),
                x509.IPAddress(ipaddress.IPv4Address('127.0.0.1'))
            ]),
            critical=False,
        ).sign(private_key, hashes.SHA256())

        script_dir = os.path.dirname(os.path.abspath(__file__))
        cert_dir = os.path.join(script_dir, 'certificates')
        
        print(f"Script directory: {script_dir}")
        print(f"Creating certificates directory at: {cert_dir}")
        
        os.makedirs(cert_dir, exist_ok=True)

        key_path = os.path.join(cert_dir, 'key.pem')
        print(f"Writing private key to: {key_path}")
        with open(key_path, "wb") as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))

        cert_path = os.path.join(cert_dir, 'cert.pem')
        print(f"Writing certificate to: {cert_path}")
        with open(cert_path, "wb") as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))

        print("\nCertificate generation complete!")
        print(f"Certificate path: {cert_path}")
        print(f"Private key path: {key_path}")
        
        # Verify files exist
        if os.path.exists(cert_path) and os.path.exists(key_path):
            print("Certificate files created successfully!")
        else:
            print("Error: Certificate files were not created!")
            sys.exit(1)
            
        return cert_path, key_path
    except Exception as e:
        print(f"Error during certificate generation: {str(e)}")
        raise

if __name__ == '__main__':
    try:
        cert_path, key_path = generate_certificates()
    except Exception as e:
        print(f"Failed to generate certificates: {str(e)}")
        sys.exit(1)
