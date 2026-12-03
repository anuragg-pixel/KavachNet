import json
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


class ReplayError(Exception):
    pass


class TamperError(Exception):
    pass


class UnknownDevice(Exception):
    pass


def derive_key(master, device_id):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=device_id.encode()).derive(master)


class DeviceChannel:
    def __init__(self, device_id, master):
        self.device_id = device_id
        self.aead = AESGCM(derive_key(master, device_id))
        self.seq = 0

    def seal(self, payload):
        self.seq += 1
        body = json.dumps({"s": self.seq, "p": payload}).encode()
        nonce = os.urandom(12)
        cipher = self.aead.encrypt(nonce, body, self.device_id.encode())
        return json.dumps({"id": self.device_id, "n": nonce.hex(), "c": cipher.hex()}).encode()


class Verifier:
    def __init__(self, master, enrolled):
        self.master = master
        self.enrolled = set(enrolled)
        self.last_seq = {}

    def open(self, packet):
        env = json.loads(packet)
        device_id = env["id"]
        if device_id not in self.enrolled:
            raise UnknownDevice(device_id)
        aead = AESGCM(derive_key(self.master, device_id))
        try:
            body = aead.decrypt(bytes.fromhex(env["n"]), bytes.fromhex(env["c"]), device_id.encode())
        except InvalidTag:
            raise TamperError(device_id)
        data = json.loads(body)
        if data["s"] <= self.last_seq.get(device_id, 0):
            raise ReplayError("%s seq %d" % (device_id, data["s"]))
        self.last_seq[device_id] = data["s"]
        return device_id, data["p"]
