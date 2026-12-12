/**
 * api.js
 * Camada de comunicação com a API REST do back-end.
 * Todas as chamadas fetch estão centralizadas aqui — nenhum outro módulo
 * deve usar fetch diretamente.
 *
 * A interface nunca vê o modelo: ela envia os dados do pedido e recebe a
 * classe prevista. Quem carrega o arquivo .pkl e faz a predição é a API.
 */

/**
 * Endereço base da API.
 *
 * Em container, o nginx repassa /api/ para o serviço da API pela rede interna
 * do Docker, então um caminho relativo funciona sem depender de porta publicada
 * no host. Fora do container (servidor estático local), cai para o Flask em
 * desenvolvimento.
 *
 * @type {string}
 */
const API_BASE = (() => {
  const servidoPorNginx = window.location.port === '' || window.location.port === '8080';
  return servidoPorNginx && window.location.protocol.startsWith('http')
    ? '/api'
    : 'http://127.0.0.1:5000';
})();

/**
 * Executa um fetch genérico e retorna o JSON da resposta.
 * Lança um Error com a mensagem do back-end em caso de falha HTTP.
 *
 * @param {string} endpoint - Caminho relativo (ex: '/predicoes/')
 * @param {RequestInit} [opcoes={}] - Opções do fetch (method, body, etc.)
 * @returns {Promise<any>} Dados JSON da resposta
 * @throws {Error} Com a mensagem de erro devolvida pela API
 */
async function apiFetch(endpoint, opcoes = {}) {
  const url = `${API_BASE}${endpoint}`;

  const config = {
    headers: { 'Content-Type': 'application/json' },
    ...opcoes,
  };

  let resposta;
  try {
    resposta = await fetch(url, config);
  } catch {
    throw new Error(
      'Não foi possível falar com a API. Verifique se o back-end está no ar.'
    );
  }

  // Tenta extrair o corpo como JSON para mensagens de erro descritivas
  let corpo = null;
  const contentType = resposta.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    corpo = await resposta.json();
  }

  if (!resposta.ok) {
    const mensagem =
      (corpo && (corpo.erro || corpo.message || corpo.msg)) ||
      `Erro ${resposta.status}: ${resposta.statusText}`;
    throw new Error(mensagem);
  }

  return corpo;
}

/**
 * Monta uma query string ignorando valores vazios, nulos ou indefinidos.
 *
 * @param {Object<string, any>} parametros
 * @returns {string} Query string iniciada por '?' ou string vazia
 */
function montarQuery(parametros = {}) {
  const busca = new URLSearchParams();

  Object.entries(parametros).forEach(([chave, valor]) => {
    if (valor !== null && valor !== undefined && valor !== '') {
      busca.append(chave, valor);
    }
  });

  const query = busca.toString();
  return query ? `?${query}` : '';
}

/* ─────────────────────────────────────────────────────────────
   MODELO — GET
   ───────────────────────────────────────────────────────────── */

/**
 * Busca os metadados do modelo carregado via GET /modelo/
 *
 * @returns {Promise<Object>} Algoritmo, métricas, versões e hash SHA-256
 */
function buscarModelo() {
  return apiFetch('/modelo/');
}

/**
 * Busca o catálogo de atributos via GET /modelo/atributos
 *
 * @returns {Promise<{numericos: Array<Object>, categoricos: Array<Object>}>}
 */
function buscarAtributos() {
  return apiFetch('/modelo/atributos');
}

/* ─────────────────────────────────────────────────────────────
   PREDIÇÕES — GET, POST, DELETE
   ───────────────────────────────────────────────────────────── */

/**
 * Envia um pedido de crédito para classificação via POST /predicoes/
 *
 * @param {Object<string, number|string>} pedido - Os 17 atributos do pedido
 * @returns {Promise<Object>} Predição criada (id, classe, resultado, rotulo…)
 */
function criarPredicao(pedido) {
  return apiFetch('/predicoes/', {
    method: 'POST',
    body: JSON.stringify(pedido),
  });
}

/**
 * Lista o histórico via GET /predicoes/ com filtro e paginação.
 *
 * @param {{resultado?: 'BOM'|'MAU', pagina?: number, por_pagina?: number}} [opcoes={}]
 * @returns {Promise<{itens: Array, paginacao: Object}>}
 */
function listarPredicoes(opcoes = {}) {
  return apiFetch(`/predicoes/${montarQuery(opcoes)}`);
}

/**
 * Busca uma predição por ID via GET /predicoes/<id>
 *
 * @param {number} id
 * @returns {Promise<Object>}
 */
function buscarPredicao(id) {
  return apiFetch(`/predicoes/${id}`);
}

/**
 * Remove uma predição do histórico via DELETE /predicoes/<id>
 *
 * @param {number} id
 * @returns {Promise<{mensagem: string}>}
 */
function removerPredicao(id) {
  return apiFetch(`/predicoes/${id}`, { method: 'DELETE' });
}
