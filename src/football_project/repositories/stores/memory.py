import hashlib


class MemoryStore:
    """Objetos en memoria, con el mismo contrato que los demás almacenes."""

    def __init__(self):
        self.objects = {}

    def read(self, key):
        return self.objects.get(key)

    def write(self, key, data):
        self.objects[key] = bytes(data)

    def stamp(self, key):
        data = self.objects.get(key)
        return None if data is None else hashlib.md5(data).hexdigest()
