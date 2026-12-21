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
        settings = read_settings()
        disabled = set(settings.get("disabled_gemini_key_labels", []))
        return [
            (label, secret)
            for label, secret in cls.list_saved_keys()
            if label not in disabled
        ]

    @classmethod
    def list_saved_keys(cls):
        backend=cls._backend()
        if not backend:return []
        result=[]
        for label in read_settings().get("gemini_key_labels",[]):
            try:
                secret=backend.get_password(cls.SERVICE,label)
            except Exception:
                # One unreadable Windows credential must not prevent the other
                # configured keys from being used.
                secret = None
            if not secret:
                for old_service in cls.LEGACY_SERVICES:
                    try:
                        secret = backend.get_password(old_service, label)
                    except Exception:
                        secret = None
                    if secret:
                        # Migrate under the new product service name and leave
                        # the legacy item intact until the user removes it.
                        backend.set_password(cls.SERVICE, label, secret)
                        break
            if secret:result.append((label,secret))
        return result

    @classmethod
    def set_enabled(cls, label, enabled):
        settings = read_settings()
        disabled = set(settings.get("disabled_gemini_key_labels", []))
        if enabled:
            disabled.discard(label)
        else:
            disabled.add(label)
        settings["disabled_gemini_key_labels"] = sorted(disabled)
        write_settings(settings)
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
