"""
# Autenticación simple con JSON (users.json)
# Estructura esperada:
# {
#   "users": [
#     {"user":"admin1","password":"adm","role":"admin","session":false}
#   ]
# }
"""
import os
import json

USERS_FILE = "users.json"



# Funciones auxiliares de persistencia




def _ensure_users_file():

    
    """
    Si el archivo users.json no existe, lo crea con la estructura inicial {"users": []}.
    """
    try:
        if not os.path.exists(USERS_FILE):
            with open(USERS_FILE, "w", encoding="utf-8") as f:
                json.dump({"users": []}, f, indent=4)
    except (IOError, OSError):


        # Si ocurre un error al crear el archivo, se ignora para no romper el sistema


        pass


def _load():


    """
    Carga y devuelve el contenido de users.json.

    Reglas:
    - Si no existe, lo crea primero.
    - Si ocurre error leyendo o la estructura no es válida, retorna {"users": []}.
    """


    try:
        _ensure_users_file()

        with open(USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict):
            return {"users": []}
        if "users" not in data:
            return {"users": []}

        return data

    except FileNotFoundError:
        return {"users": []}
    except json.JSONDecodeError:
        return {"users": []}
    except (IOError, OSError):
        return {"users": []}
    pass


def _save(data):

    """
    Guarda la información en users.json con indentación para que sea legible.
    """

    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except (IOError, OSError):
        pass



# Validaciones




def _valid_role(role):

    """
    Valida si el rol es permitido.
    Roles válidos: admin, supervisor, viewer.
    """
    try:
        return isinstance(role, str) and role in ["admin", "supervisor", "viewer"]
    except Exception:
        return False
    pass



# API principal de autenticación




def findUser(user):

    """
    Busca un usuario por nombre.
    Retorna el diccionario del usuario si existe, o None si no.
    """
    try:
        if not user:
            return None

        data = _load()

        for u in data["users"]:
            if u.get("user") == user:
                return u

        return None

    except Exception:
        return None
    pass


def registerUser(user, password, role):

    """
    Registra un nuevo usuario en users.json.

    Validaciones:
    - user y password no vacíos
    - role válido
    - no debe existir ya un usuario con el mismo nombre

    Retorna:
    - "ok"
    - "datos inválidos"
    - "el usuario ya existe"
    """

    try:
        if not user or not password or not role:
            return "datos inválidos"

        if not _valid_role(role):
            return "datos inválidos"

        data = _load()

        for u in data["users"]:
            if u.get("user") == user:
                return "el usuario ya existe"

        new_user = {
            "user": user,
            "password": password,
            "role": role,
            "session": False
        }

        data["users"].append(new_user)
        _save(data)

        return "ok"

    except Exception:
        return "datos inválidos"
    pass


def openCloseSession(user, password, flag):

    """
    Abre o cierra sesión para un usuario.

    Parámetros:
    - user: nombre del usuario
    - password: contraseña
    - flag: True -> abrir sesión, False -> cerrar sesión

    Validaciones:
    - user y password no vacíos
    - usuario debe existir
    - contraseña debe coincidir
    """


    try:
        if not user or not password:
            return "datos inválidos"

        data = _load()

        for u in data["users"]:
            if u.get("user") == user:

                if u.get("password") != password:
                    return "credenciales equivocadas"

                u["session"] = bool(flag)
                _save(data)

                return "ok"

        return "credenciales equivocadas"

    except Exception:
        return "datos inválidos"
    pass


def hasRole(user, allowed_roles):


    """
    Verifica si el usuario tiene uno de los roles permitidos.

    Validaciones:
    - usuario debe existir
    - debe tener sesión activa
    - su rol debe estar en allowed_roles
    """


    try:
        if not user:
            return False

        data = _load()

        for u in data["users"]:
            if u.get("user") == user:



                # validar sesión activa


                if not u.get("session", False):
                    return False

                return u.get("role") in allowed_roles

        return False

    except Exception:
        return False
    pass