import uuid
from ..settings import read_settings, write_settings

class KeyStore:
    SERVICE="resume-mate-gemini"
    LEGACY_SERVICES = ("resume-bot-gemini",)
    @staticmethod
    def _backend():
        try:
            import keyring
            return keyring if keyring.get_keyring().priority>0 else None
        except Exception:return None
    @classmethod
    def list_keys(cls):
        backend=cls._backend()
        if not backend:return []
        result=[]
        for label in read_settings().get("gemini_key_labels",[]):
            secret=backend.get_password(cls.SERVICE,label)
            if not secret:
                for old_service in cls.LEGACY_SERVICES:
                    secret = backend.get_password(old_service, label)
                    if secret:
                        # Migrate under the new product service name and leave
                        # the legacy item intact until the user removes it.
                        backend.set_password(cls.SERVICE, label, secret)
                        break
            if secret:result.append((label,secret))
        return result
    @classmethod
    def add(cls,secret):
        backend=cls._backend()
        if not backend:raise RuntimeError("No working OS credential store is available.")
        label=f"Gemini key {uuid.uuid4().hex[:8]}";backend.set_password(cls.SERVICE,label,secret.strip())
        settings=read_settings();settings.setdefault("gemini_key_labels",[]).append(label);write_settings(settings);return label
    @classmethod
    def remove(cls,label):
        backend=cls._backend()
        if backend:
            try:backend.delete_password(cls.SERVICE,label)
            except Exception:pass
        settings=read_settings();settings["gemini_key_labels"]=[x for x in settings.get("gemini_key_labels",[]) if x!=label];write_settings(settings)
