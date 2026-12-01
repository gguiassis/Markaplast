import { describe, expect, it } from "vitest";
import { mensagemDeErro } from "./erros.js";

describe("mensagens de erro da API", () => {
  it("transforma a lista de validação do FastAPI em texto legível", () => {
    const detail = [
      { type: "string_pattern_mismatch", loc: ["body", "username"], msg: "String should match pattern" },
      { type: "string_too_short", loc: ["body", "senha"], msg: "String should have at least 8 characters" },
    ];
    expect(mensagemDeErro(detail, 422)).toBe("Dados inválidos. Verifique: usuário, senha.");
  });

  it("mantém a mensagem em texto do backend", () => {
    expect(mensagemDeErro("Pedido não encontrado", 404)).toBe("Pedido não encontrado");
  });

  it("nunca devolve [object Object]", () => {
    expect(mensagemDeErro({ foo: 1 }, 400)).not.toContain("[object Object]");
    expect(mensagemDeErro([{ loc: ["body"] }], 422)).toBe("Dados inválidos. Verifique os campos preenchidos.");
  });
});
