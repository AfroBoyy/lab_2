import os
import json
import csv
from datetime import datetime, date
from auth import openCloseSession, hasRole, findUser

# Archivos de persistencia


DB_FILE = "db.json"
CONTRACTS_CSV = "contracts.csv"
TRACKINGS_CSV = "trackings.csv"




# Funciones de persistencia



def _ensure_db():
    """
    Si db.json no existe, lo crea con la estructura inicial {"contracts": []}.
    """
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump({"contracts": []}, f, indent=4)


def _load_db():

    """
    Carga el contenido de db.json.
    Si no existe o está dañado, retorna {"contracts": []}.
    """

    try:
        _ensure_db()
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict):
            return {"contracts": []}
        if "contracts" not in data:
            return {"contracts": []}

        return data

    except FileNotFoundError:
        return {"contracts": []}
    except json.JSONDecodeError:
        return {"contracts": []}
    except Exception:
        return {"contracts": []}


def _save_db(data):

    """
    Guarda el contenido en db.json con indentación para que sea legible.
    """

    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)



# Funciones auxiliares de validación



def _parse_date_ddmmyyyy(s):

    """
    Convierte una fecha en formato dd/mm/aaaa a tipo date.
    Ejemplo: "15/02/2026" date(2026, 2, 15).
    """

    return datetime.strptime(s, "%d/%m/%Y").date()


def _valid_email(e):

    """
    Validación básica de correo electrónico.
    """

    if not isinstance(e, str) or " " in e or e.count("@") != 1:
        return False
    left, right = e.split("@")
    return left != "" and right != "" and "." in right


def _valid_status(s):

    """
    Valida que el estado del contrato sea uno de los permitidos.
    """

    return s in ["ACTIVO", "SUSPENDIDO", "TERMINADO"]


def _to_positive_float(x):

    """
    Intenta convertir x a float positivo.
    """

    try:
        x = float(x)
        if x > 0:
            return x
        return None
    except (ValueError, TypeError):
        return None


def _find_contract(data, number):
    
    """
    Busca un contrato por número dentro de data["contracts"].
    """

    for c in data["contracts"]:
        if c["number"] == number:
            return c
    return None



# API principal de contratos



def registerContract(number, contractor, obj, start, end, value, supervisor, status, email):

    """
    Registra un contrato nuevo con validaciones.
    """

    if not all([number, contractor, obj, start, end, value, supervisor, status, email]):
        return "datos inválidos"

    if not _valid_status(status):
        return "datos inválidos"

    if not _valid_email(email):
        return "datos inválidos"

    value = _to_positive_float(value)
    if value is None:
        return "datos inválidos"

    try:
        d1 = _parse_date_ddmmyyyy(start)
        d2 = _parse_date_ddmmyyyy(end)
    except ValueError:
        return "formato de fecha inválido"

    if d1 > d2:
        return "rango de fechas inválido"

    data = _load_db()
    if _find_contract(data, number):
        return "el número ya existe"

    new_contract = {
        "number": number,
        "contractor": contractor,
        "object": obj,
        "start": start,
        "end": end,
        "value": value,
        "supervisor": supervisor,
        "status": status,
        "email": email,
        "trackings": []
    }

    data["contracts"].append(new_contract)
    _save_db(data)
    return "ok"


def listContracts():

    """
    Devuelve la lista de contratos ordenada alfabéticamente por contratista (contractor)

    """
    data = _load_db()
    contracts = data["contracts"]


    # Ordenamiento (simple) 


    for i in range(len(contracts)):
        for j in range(i + 1, len(contracts)):
            if contracts[i]["contractor"] > contracts[j]["contractor"]:
                contracts[i], contracts[j] = contracts[j], contracts[i]

    result = []
    for c in contracts:
        result.append({
            "number": c["number"],
            "contractor": c["contractor"],
            "object": c["object"],
            "start": c["start"],
            "end": c["end"],
            "value": c["value"],
            "supervisor": c["supervisor"],
            "status": c["status"],
            "email": c["email"]
        })

    return result



def searchContract(number):
    """
    Busca un contrato por número y lo retorna completo.
    """

    if not number:
        return None
    data = _load_db()
    return _find_contract(data, number)



# API de seguimientos



def addTracking(number, date_str, desc, progress, obs):

    """
    Agrega un seguimiento a un contrato existente.
    """

    if not number or not date_str or not desc:
        return "datos inválidos"

    try:
        _parse_date_ddmmyyyy(date_str)
    except:
        return "formato de fecha inválido"

    try:
        progress = int(progress)
        if progress < 0 or progress > 100:
            return "datos inválidos"
    except (ValueError, TypeError):
        return "datos inválidos"

    data = _load_db()
    contract = _find_contract(data, number)
    if not contract:
        return "contrato no encontrado"

    new_id = len(contract["trackings"]) + 1
    contract["trackings"].append({
        "id": new_id,
        "date": date_str,
        "desc": desc,
        "progress": progress,
        "obs": obs
    })

    _save_db(data)
    return "ok"


def listTrackings(number):

    """
    Lista los seguimientos de un contrato.
    """

    if not number:
        return "datos inválidos"

    data = _load_db()
    contract = _find_contract(data, number)
    if not contract:
        return "contrato no encontrado"

    return contract["trackings"]


def avgProgress(number):

    """
    Calcula el promedio de avance (progress) de un contrato.
    """

    if not number:
        return "datos inválidos"

    data = _load_db()
    contract = _find_contract(data, number)
    if not contract:
        return "contrato no encontrado"

    trackings = contract["trackings"]
    if not trackings:
        return {"number": number, "count": 0, "avg_progress": 0.0}

    total = sum(t["progress"] for t in trackings)
    avg = total / len(trackings)

    return {"number": number, "count": len(trackings), "avg_progress": avg}




# Estadísticas




def stats():

    """
    Calcula estadísticas generales del sistema.
    """

    data = _load_db()
    contracts = data["contracts"]

    total_contracts = len(contracts)
    total_by_status = {"ACTIVO": 0, "SUSPENDIDO": 0, "TERMINADO": 0}
    total_value = 0
    max_contract = None
    min_contract = None
    soon_to_end = []
    today = date.today()

    for c in contracts:
        # Contamos por estado
        status = c.get("status")
        if status in total_by_status:
            total_by_status[status] += 1

        # Suma de valores y búsqueda del máximo y mínimo
        value = c.get("value", 0)
        if isinstance(value, (int, float)):
            total_value += value
            if not max_contract or value > max_contract["value"]:
                max_contract = c
            if not min_contract or value < min_contract["value"]:
                min_contract = c

        # Contratos que vencen en menos de 30 días
        try:
            end_date = _parse_date_ddmmyyyy(c.get("end", ""))
            days_left = (end_date - today).days
            if 0 <= days_left <= 30:
                soon_to_end.append(c.get("number"))
        except ValueError:
            continue

    avg_value = total_value / total_contracts if total_contracts > 0 else 0

    return {
        "total_contracts": total_contracts,
        "total_by_status": total_by_status,
        "total_value": total_value,
        "avg_value": avg_value,
        "max_contract": max_contract,
        "min_contract": min_contract,
        "contracts-pronta-end": soon_to_end
    }



# Exportación a CSV


def exportCsv(user, password):

    """
    Exporta la información a dos archivos CSV, pero solo si el usuario
    tiene rol admin y sesión activa.

    Parámetros:
    - user: nombre del usuario
    - password: contraseña del usuario

    Archivos generados:
    - contracts.csv
    - trackings.csv

    Retorna:
    - ok si la exportación fue exitosa
    -datos inválidos si faltan datos
    - credenciales equivocadas si usuario/contraseña no son correctos
    - no permitido si el rol no es admin o no tiene sesión activa
    """

    if not user or not password:
        return "datos inválidos"

    # Validar credenciales
    u = findUser(user)
    if not u or u.get("password") != password:
        return "credenciales equivocadas"

    # Validar rol y sesión activa
    if not hasRole(user, ["admin"]):
        return "no permitido"

    data = _load_db()
    contracts = data["contracts"]

    
    # Exportar contratos a contracts.csv
    

    try:
        with open(CONTRACTS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "number", "contractor", "object",
                "start", "end", "value",
                "supervisor", "status", "email"
            ])
            for c in contracts:
                writer.writerow([
                    c.get("number"),
                    c.get("contractor"),
                    c.get("object"),
                    c.get("start"),
                    c.get("end"),
                    c.get("value"),
                    c.get("supervisor"),
                    c.get("status"),
                    c.get("email")
                ])
    except (IOError, OSError):
        return "error escribiendo contracts.csv"



    # Exportar seguimientos a trackings.csv


    try:
        with open(TRACKINGS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "number", "id", "date",
                "desc", "progress", "obs"
            ])
            for c in contracts:
                number = c.get("number")
                trackings = c.get("trackings", [])
                if not isinstance(trackings, list):
                    continue
                for t in trackings:
                    writer.writerow([
                        number,
                        t.get("id"),
                        t.get("date"),
                        t.get("desc"),
                        t.get("progress"),
                        t.get("obs")
                    ])
                    
    except (IOError, OSError):
        return "error escribiendo trackings.csv"

    return "ok"