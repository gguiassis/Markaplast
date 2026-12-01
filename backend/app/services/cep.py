import httpx


def normalizar_cep(cep: str) -> str:
    return "".join(char for char in str(cep or "") if char.isdigit())


class CepIndisponivelError(RuntimeError):
    """Nenhum serviço de CEP respondeu (falha de rede, tempo esgotado ou erro do provedor)."""


async def _consultar(client: httpx.AsyncClient, url: str) -> httpx.Response | None:
    # Falha de rede em um provedor não pode derrubar a requisição: tenta o próximo.
    try:
        return await client.get(url)
    except httpx.HTTPError:
        return None


async def consultar_cep(cep: str) -> dict:
    cep_limpo = normalizar_cep(cep)
    if len(cep_limpo) != 8:
        raise ValueError("O CEP deve conter 8 dígitos")

    timeout = httpx.Timeout(6.0)
    algum_respondeu = False
    async with httpx.AsyncClient(timeout=timeout) as client:
        viacep = await _consultar(client, f"https://viacep.com.br/ws/{cep_limpo}/json/")
        if viacep is not None:
            algum_respondeu = True
        if viacep is not None and viacep.status_code == 200:
            data = viacep.json()
            if not data.get("erro"):
                return {
                    "cep": data.get("cep", cep_limpo),
                    "logradouro": data.get("logradouro", ""),
                    "bairro": data.get("bairro", ""),
                    "cidade": data.get("localidade", ""),
                    "uf": data.get("uf", ""),
                    "ibge": data.get("ibge", ""),
                    "origem": "ViaCEP",
                }

        brasilapi = await _consultar(client, f"https://brasilapi.com.br/api/cep/v2/{cep_limpo}")
        if brasilapi is not None:
            algum_respondeu = True
        if brasilapi is not None and brasilapi.status_code == 200:
            data = brasilapi.json()
            return {
                "cep": data.get("cep", cep_limpo),
                "logradouro": data.get("street", ""),
                "bairro": data.get("neighborhood", ""),
                "cidade": data.get("city", ""),
                "uf": data.get("state", ""),
                "ibge": data.get("city_ibge", ""),
                "origem": "BrasilAPI",
            }

    if not algum_respondeu:
        raise CepIndisponivelError(
            "Serviço de consulta de CEP indisponível no momento. Preencha o endereço manualmente."
        )
    raise LookupError("CEP não encontrado")
