const NOMES_CAMPOS = {
  username: "usuário",
  senha: "senha",
  nome: "nome",
  perfil: "perfil",
  vendedor: "vendedor",
  quantidade: "quantidade",
  valor: "valor",
  valorTampa: "valor da tampa",
  produto: "produto",
  cliente: "cliente",
  regiao: "região",
  pedidoIds: "pedidos",
  periodo: "período",
  escopo: "escopo",
  alca: "alça",
  precoBase: "preço base",
  valorTampaPadrao: "valor da tampa padrão",
  estoqueAtual: "estoque atual",
  estoqueReservado: "estoque reservado",
  estoqueMinimo: "estoque mínimo",
  tipo: "tipo",
};

// O FastAPI devolve erros de validação (422) como uma lista de objetos em inglês.
// Sem este tratamento a tela mostrava "[object Object]".
export function mensagemDeErro(detail, status) {
  if (Array.isArray(detail)) {
    const campos = [...new Set(detail.map((erro) => {
      const campo = Array.isArray(erro?.loc) ? erro.loc[erro.loc.length - 1] : "";
      return NOMES_CAMPOS[campo] || campo;
    }).filter((campo) => campo && campo !== "body"))];
    return campos.length
      ? `Dados inválidos. Verifique: ${campos.join(", ")}.`
      : "Dados inválidos. Verifique os campos preenchidos.";
  }
  if (detail && typeof detail === "object") return detail.msg || "Não foi possível concluir a operação.";
  return detail || `Erro HTTP ${status}`;
}
