
import { useEffect, useState } from 'react'
import './App.css'

const moeda = (valor) =>
  Number(valor || 0).toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  })

async function api(path, method = 'GET', body) {
  const response = await fetch(`/api${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : JSON.stringify(data.detail || data)
    )
  }

  return data
}

const clienteVazio = {
  nome: '',
  telefone: '',
  cpf: '',
  cep: '',
  logradouro: '',
  numero: '',
  bairro: '',
  cidade: '',
  uf: 'GO',
}

function App() {
  const [pagina, setPagina] = useState('Inicio')
  const [produtos, setProdutos] = useState([])
  const [clientes, setClientes] = useState([])
  const [estoque, setEstoque] = useState([])
  const [vendas, setVendas] = useState([])
  const [contas, setContas] = useState([])
  const [mensagem, setMensagem] = useState('')
  const [erro, setErro] = useState('')
  const [ocupado, setOcupado] = useState(false)

  const [cliente, setCliente] = useState(clienteVazio)

  const [produtoId, setProdutoId] = useState('')
  const [quantidade, setQuantidade] = useState(1)
  const [tipoVenda, setTipoVenda] = useState('COM_TROCA')
  const [valorCarga, setValorCarga] = useState('')
  const [valorVasilhame, setValorVasilhame] = useState('')
  const [itens, setItens] = useState([])
  const [clienteVenda, setClienteVenda] = useState('')
  const [forma, setForma] = useState('PIX')
  const [valorPago, setValorPago] = useState('')
  const [vencimento, setVencimento] = useState('')

  const [estoqueId, setEstoqueId] = useState('')
  const [cheios, setCheios] = useState(0)
  const [vazios, setVazios] = useState(0)

  const [contaId, setContaId] = useState('')
  const [recebimento, setRecebimento] = useState('')
  const [formaRecebimento, setFormaRecebimento] = useState('PIX')

  const [precoId, setPrecoId] = useState('')
  const [novoPreco, setNovoPreco] = useState('')
  const [novoVasilhame, setNovoVasilhame] = useState('')

  async function carregar() {
    const dados = await Promise.all([
      api('/produtos'),
      api('/clientes?limite=100'),
      api('/estoque'),
      api('/vendas?limite=100'),
      api('/financeiro/contas?limite=100'),
    ])

    setProdutos(dados[0])
    setClientes(dados[1])
    setEstoque(dados[2])
    setVendas(dados[3])
    setContas(dados[4])
  }

  useEffect(() => {
    carregar().catch((e) => setErro(e.message))
  }, [])

  async function executar(acao, sucesso) {
    setErro('')
    setMensagem('')
    setOcupado(true)

    try {
      await acao()
      setMensagem(sucesso)
      await carregar()
    } catch (e) {
      setErro(e.message)
    } finally {
      setOcupado(false)
    }
  }

  function navegar(destino) {
    setPagina(destino)
    setMensagem('')
    setErro('')
  }

  function escolherProduto(id) {
    setProdutoId(id)

    const produto = produtos.find(
      (p) => p.id === Number(id)
    )

    setValorCarga(produto?.preco_venda || '')
    setValorVasilhame(produto?.preco_vasilhame || '')
  }

  function adicionarItem(e) {
    e.preventDefault()
    setErro('')

    const produto = produtos.find(
      (p) => p.id === Number(produtoId)
    )

    if (!produto || Number(quantidade) <= 0) {
      setErro('Selecione um produto e uma quantidade válida.')
      return
    }

    setItens([
      ...itens,
      {
        produto_id: produto.id,
        nome: produto.nome,
        quantidade: Number(quantidade),
        tipo_venda: tipoVenda,
        valor_unitario: Number(valorCarga),
        valor_vasilhame:
          tipoVenda === 'SEM_TROCA'
            ? Number(valorVasilhame)
            : 0,
      },
    ])
  }

  const totalCentavos = itens.reduce(
    (soma, item) =>
      soma +
      item.quantidade *
        (
          Math.round(item.valor_unitario * 100) +
          Math.round(item.valor_vasilhame * 100)
        ),
    0
  )

  const total = totalCentavos / 100
  const saldo = (
    totalCentavos - Math.round(Number(valorPago || 0) * 100)
  ) / 100

  async function finalizarVenda(e) {
    e.preventDefault()

    await executar(async () => {
      if (!itens.length) {
        throw new Error('Adicione pelo menos um produto.')
      }

      await api('/vendas', 'POST', {
        cliente_id: clienteVenda
          ? Number(clienteVenda)
          : null,

        itens: itens.map(({ nome, ...item }) => item),

        pagamentos:
          Number(valorPago) > 0
            ? [
                {
                  forma_pagamento: forma,
                  valor: Number(valorPago),
                },
              ]
            : [],

        data_vencimento: saldo > 0
          ? vencimento || null
          : null,
      })

      setItens([])
      setValorPago('')
      setClienteVenda('')
      setVencimento('')
    }, 'Venda registrada com sucesso!')
  }

  const pendentes = contas.filter(
    (c) => Number(c.saldo_pendente) > 0
  )

  const menu = [
    ['Inicio', '▦', 'Visão geral'],
    ['Vendas', '🛒', 'Vendas'],
    ['Clientes', '♙', 'Clientes'],
    ['Produtos', '▤', 'Produtos'],
    ['Estoque', '▣', 'Estoque'],
    ['Financeiro', '$', 'Financeiro'],
  ]

  const formas = [
    'PIX',
    'DINHEIRO',
    'CARTAO_CREDITO',
    'CARTAO_DEBITO',
  ]

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">🔥</div>
          <div>
            <strong>GasManager</strong>
            <small>Gestão inteligente</small>
          </div>
        </div>

        <p className="menu-label">GERENCIAMENTO</p>

        <nav>
          {menu.map(([id, icone, nome]) => (
            <button
              key={id}
              className={pagina === id ? 'active' : ''}
              onClick={() => navegar(id)}
            >
              <span>{icone}</span>
              {nome}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className="dot"></span>
          GasManager v0.1.0
        </div>
      </aside>

      <main>
        <header>
          <div>
            <small>PAINEL ADMINISTRATIVO</small>
            <h1>
              {pagina === 'Inicio' ? 'Visão geral' : pagina}
            </h1>
          </div>

          <button
            className="secondary"
            onClick={() =>
              carregar().catch((e) => setErro(e.message))
            }
          >
            ↻ Atualizar
          </button>
        </header>

        {erro && <div className="error">{erro}</div>}
        {mensagem && (
          <div className="success">{mensagem}</div>
        )}

        {pagina === 'Inicio' && (
          <>
            <div className="welcome">
              <small>SEU NEGÓCIO EM UM SÓ LUGAR</small>
              <h2>Bem-vindo ao GasManager!</h2>
              <p>
                Acompanhe suas vendas, estoque e
                recebimentos.
              </p>
              <button onClick={() => navegar('Vendas')}>
                + Nova venda
              </button>
            </div>

            <div className="metrics">
              <div className="panel metric">
                <small>Vendas listadas</small>
                <h2>
                  {moeda(
                    vendas
                      .filter((v) => v.status === 'REALIZADA')
                      .reduce(
                        (s, v) => s + Number(v.valor_total),
                        0
                      )
                  )}
                </h2>
              </div>

              <div className="panel metric">
                <small>Saldo a receber listado</small>
                <h2>
                  {moeda(
                    pendentes.reduce(
                      (s, c) => s + Number(c.saldo_pendente),
                      0
                    )
                  )}
                </h2>
              </div>

              <div className="panel metric">
                <small>Clientes listados</small>
                <h2>{clientes.length}</h2>
              </div>

              <div className="panel metric">
                <small>Estoque cheio</small>
                <h2>
                  {estoque.reduce(
                    (s, e) => s + e.quantidade_cheios,
                    0
                  )}
                </h2>
              </div>
            </div>

            <section className="panel">
              <h3>Posição do estoque</h3>

              <div className="stock-grid">
                {estoque.map((e) => (
                  <div className="stock-card" key={e.produto_id}>
                    <strong>{e.nome}</strong>
                    <div className="stock-numbers">
                      <div>
                        <small>Cheios</small>
                        <h2>{e.quantidade_cheios}</h2>
                      </div>
                      <div>
                        <small>Vazios</small>
                        <h2>{e.quantidade_vazios}</h2>
                      </div>
                    </div>
                    <small>
                      {e.inicializado
                        ? 'Estoque inicializado'
                        : 'Aguardando saldo inicial'}
                    </small>
                  </div>
                ))}
              </div>
            </section>
          </>
        )}

        {pagina === 'Clientes' && (
          <>
            <section className="panel">
              <h3>Novo cliente</h3>

              <form
                onSubmit={(e) => {
                  e.preventDefault()

                  executar(async () => {
                    await api('/clientes', 'POST', {
                      ...cliente,
                      cpf: cliente.cpf || null,
                      cep: cliente.cep || null,
                    })

                    setCliente(clienteVazio)
                  }, 'Cliente cadastrado!')
                }}
              >
                <div className="form-grid">
                  {Object.keys(clienteVazio).map((campo) => (
                    <label key={campo}>
                      {campo.replaceAll('_', ' ')}
                      <input
                        required={!['cpf', 'cep'].includes(campo)}
                        value={cliente[campo]}
                        onChange={(e) =>
                          setCliente({
                            ...cliente,
                            [campo]: e.target.value,
                          })
                        }
                      />
                    </label>
                  ))}
                </div>

                <button disabled={ocupado}>
                  Cadastrar cliente
                </button>
              </form>
            </section>

            <section className="panel">
              <h3>Clientes cadastrados</h3>
              <table>
                <thead>
                  <tr>
                    <th>Nome</th>
                    <th>Telefone</th>
                    <th>Cidade</th>
                    <th>Situação</th>
                  </tr>
                </thead>
                <tbody>
                  {clientes.map((c) => (
                    <tr key={c.id}>
                      <td>{c.nome}</td>
                      <td>{c.telefone}</td>
                      <td>{c.cidade}</td>
                      <td>{c.ativo ? 'Ativo' : 'Inativo'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </>
        )}

        {pagina === 'Produtos' && (
          <>
            <section className="panel">
              <h3>Produtos cadastrados</h3>
              <table>
                <thead>
                  <tr>
                    <th>Código</th>
                    <th>Produto</th>
                    <th>Carga</th>
                    <th>Vasilhame</th>
                  </tr>
                </thead>
                <tbody>
                  {produtos.map((p) => (
                    <tr key={p.id}>
                      <td>{p.codigo}</td>
                      <td>{p.nome}</td>
                      <td>{moeda(p.preco_venda)}</td>
                      <td>{moeda(p.preco_vasilhame)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section className="panel">
              <h3>Atualizar preços</h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault()

                  executar(
                    () =>
                      api(`/produtos/${precoId}`, 'PATCH', {
                        preco_venda: Number(novoPreco),
                        preco_vasilhame: Number(novoVasilhame),
                      }),
                    'Preços atualizados!'
                  )
                }}
              >
                <div className="form-grid">
                  <label>
                    Produto
                    <select
                      required
                      value={precoId}
                      onChange={(e) => {
                        const id = e.target.value
                        const p = produtos.find(
                          (p) => p.id === Number(id)
                        )
                        setPrecoId(id)
                        setNovoPreco(p?.preco_venda || '')
                        setNovoVasilhame(
                          p?.preco_vasilhame || ''
                        )
                      }}
                    >
                      <option value="">Selecione</option>
                      {produtos.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.nome}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Preço da carga
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={novoPreco}
                      onChange={(e) => setNovoPreco(e.target.value)}
                    />
                  </label>

                  <label>
                    Preço do vasilhame
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={novoVasilhame}
                      onChange={(e) =>
                        setNovoVasilhame(e.target.value)
                      }
                    />
                  </label>
                </div>
                <button disabled={ocupado}>
                  Salvar preços
                </button>
              </form>
            </section>
          </>
        )}

        {pagina === 'Vendas' && (
          <>
            <section className="panel">
              <h3>Adicionar produtos</h3>

              <form onSubmit={adicionarItem}>
                <div className="form-grid">
                  <label>
                    Produto
                    <select
                      required
                      value={produtoId}
                      onChange={(e) =>
                        escolherProduto(e.target.value)
                      }
                    >
                      <option value="">Selecione</option>

                      {produtos.filter((p) => p.ativo).map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.nome}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Quantidade
                    <input
                      required
                      type="number"
                      min="1"
                      value={quantidade}
                      onChange={(e) => setQuantidade(e.target.value)}
                    />
                  </label>

                  <label>
                    Tipo de venda
                    <select
                      value={tipoVenda}
                      onChange={(e) => setTipoVenda(e.target.value)}
                    >
                      <option value="COM_TROCA">Com troca</option>
                      <option value="SEM_TROCA">Sem troca</option>
                    </select>
                  </label>

                  <label>
                    Valor da carga
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={valorCarga}
                      onChange={(e) => setValorCarga(e.target.value)}
                    />
                  </label>

                  {tipoVenda === 'SEM_TROCA' && (
                    <label>
                      Valor do vasilhame
                      <input
                        required
                        type="number"
                        min="0"
                        step="0.01"
                        value={valorVasilhame}
                        onChange={(e) =>
                          setValorVasilhame(e.target.value)
                        }
                      />
                    </label>
                  )}
                </div>

                <button>+ Adicionar item</button>
              </form>
            </section>

            <section className="panel">
              <h3>Itens da venda</h3>

              <table>
                <thead>
                  <tr>
                    <th>Produto</th>
                    <th>Quantidade</th>
                    <th>Tipo</th>
                    <th>Total</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {itens.map((item, i) => (
                    <tr key={i}>
                      <td>{item.nome}</td>
                      <td>{item.quantidade}</td>
                      <td>{item.tipo_venda.replaceAll('_', ' ')}</td>
                      <td>
                        {moeda(
                          item.quantidade *
                            (item.valor_unitario + item.valor_vasilhame)
                        )}
                      </td>
                      <td>
                        <button
                          className="danger"
                          onClick={() =>
                            setItens(itens.filter((_, j) => j !== i))
                          }
                        >
                          Remover
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!itens.length && (
                <p className="muted">Nenhum item adicionado.</p>
              )}

              <div className="sale-total">
                Total da venda
                <h2>{moeda(total)}</h2>
              </div>
            </section>

            <section className="panel">
              <h3>Pagamento</h3>

              <form onSubmit={finalizarVenda}>
                <div className="form-grid">
                  <label>
                    Cliente
                    <select
                      required={saldo > 0}
                      value={clienteVenda}
                      onChange={(e) => setClienteVenda(e.target.value)}
                    >
                      <option value="">Não identificado</option>
                      {clientes.filter((c) => c.ativo).map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.nome}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Forma de pagamento
                    <select
                      value={forma}
                      onChange={(e) => setForma(e.target.value)}
                    >
                      {formas.map((f) => (
                        <option key={f}>{f}</option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Valor recebido
                    <input
                      type="number"
                      min="0"
                      max={total}
                      step="0.01"
                      value={valorPago}
                      onChange={(e) => setValorPago(e.target.value)}
                    />
                  </label>

                  {saldo > 0 && (
                    <label>
                      Data de vencimento
                      <input
                        required
                        type="date"
                        value={vencimento}
                        onChange={(e) => setVencimento(e.target.value)}
                      />
                    </label>
                  )}
                </div>

                <button
                  type="button"
                  className="secondary"
                  onClick={() => setValorPago(total)}
                >
                  Pagar valor integral
                </button>

                <p>Saldo a receber: {moeda(saldo)}</p>

                <button disabled={ocupado || !itens.length}>
                  Finalizar venda
                </button>
              </form>
            </section>

            <section className="panel">
              <h3>Histórico de vendas</h3>

              <table>
                <thead>
                  <tr>
                    <th>Venda</th>
                    <th>Data</th>
                    <th>Valor</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {vendas.map((v) => (
                    <tr key={v.id}>
                      <td>#{v.id}</td>
                      <td>
                        {new Date(v.data_venda).toLocaleString('pt-BR')}
                      </td>
                      <td>{moeda(v.valor_total)}</td>
                      <td>{v.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </>
        )}

        {pagina === 'Estoque' && (
          <>
            <section className="panel">
              <h3>Estoque atual</h3>

              <table>
                <thead>
                  <tr>
                    <th>Produto</th>
                    <th>Cheios</th>
                    <th>Vazios</th>
                    <th>Total</th>
                    <th>Situação</th>
                  </tr>
                </thead>
                <tbody>
                  {estoque.map((e) => (
                    <tr key={e.produto_id}>
                      <td>{e.nome}</td>
                      <td>{e.quantidade_cheios}</td>
                      <td>{e.quantidade_vazios}</td>
                      <td>{e.quantidade_total}</td>
                      <td>
                        {e.inicializado
                          ? 'Inicializado'
                          : 'Pendente'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section className="panel">
              <h3>Inicializar estoque</h3>
              <p className="muted">
                Informe as quantidades da contagem física.
              </p>

              <form
                onSubmit={(e) => {
                  e.preventDefault()

                  executar(
                    () =>
                      api('/estoque/inicializar', 'POST', {
                        produto_id: Number(estoqueId),
                        quantidade_cheios: Number(cheios),
                        quantidade_vazios: Number(vazios),
                      }),
                    'Estoque inicializado!'
                  )
                }}
              >
                <div className="form-grid">
                  <label>
                    Produto
                    <select
                      required
                      value={estoqueId}
                      onChange={(e) => setEstoqueId(e.target.value)}
                    >
                      <option value="">Selecione</option>
                      {estoque
                        .filter((e) => !e.inicializado && e.ativo)
                        .map((e) => (
                          <option
                            key={e.produto_id}
                            value={e.produto_id}
                          >
                            {e.nome}
                          </option>
                        ))}
                    </select>
                  </label>

                  <label>
                    Vasilhames cheios
                    <input
                      required
                      type="number"
                      min="0"
                      value={cheios}
                      onChange={(e) => setCheios(e.target.value)}
                    />
                  </label>

                  <label>
                    Vasilhames vazios
                    <input
                      required
                      type="number"
                      min="0"
                      value={vazios}
                      onChange={(e) => setVazios(e.target.value)}
                    />
                  </label>
                </div>

                <button disabled={ocupado}>
                  Registrar saldo inicial
                </button>
              </form>
            </section>
          </>
        )}

        {pagina === 'Financeiro' && (
          <>
            <section className="panel">
              <h3>Contas a receber</h3>

              <table>
                <thead>
                  <tr>
                    <th>Venda</th>
                    <th>Cliente</th>
                    <th>Original</th>
                    <th>Recebido</th>
                    <th>Pendente</th>
                    <th>Situação</th>
                  </tr>
                </thead>
                <tbody>
                  {contas.map((c) => (
                    <tr key={c.id}>
                      <td>#{c.venda_id}</td>
                      <td>{c.nome_cliente || 'Não identificado'}</td>
                      <td>{moeda(c.valor_original)}</td>
                      <td>{moeda(c.valor_recebido)}</td>
                      <td>{moeda(c.saldo_pendente)}</td>
                      <td>
                        <span className="status">
                          {c.status.replaceAll('_', ' ')}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section className="panel">
              <h3>Registrar recebimento</h3>

              <form
                onSubmit={(e) => {
                  e.preventDefault()

                  executar(async () => {
                    await api(
                      `/financeiro/contas/${contaId}/pagamentos`,
                      'POST',
                      {
                        forma_pagamento: formaRecebimento,
                        valor: Number(recebimento),
                      }
                    )

                    setRecebimento('')
                    setContaId('')
                  }, 'Recebimento registrado!')
                }}
              >
                <div className="form-grid">
                  <label>
                    Conta pendente
                    <select
                      required
                      value={contaId}
                      onChange={(e) => setContaId(e.target.value)}
                    >
                      <option value="">Selecione</option>
                      {pendentes.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.nome_cliente} — {moeda(c.saldo_pendente)}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Forma de pagamento
                    <select
                      value={formaRecebimento}
                      onChange={(e) =>
                        setFormaRecebimento(e.target.value)
                      }
                    >
                      {formas.map((f) => (
                        <option key={f}>{f}</option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Valor recebido
                    <input
                      required
                      type="number"
                      min="0.01"
                      step="0.01"
                      value={recebimento}
                      onChange={(e) => setRecebimento(e.target.value)}
                    />
                  </label>
                </div>

                <button disabled={ocupado}>
                  Registrar pagamento
                </button>
              </form>
            </section>
          </>
        )}
      </main>
    </div>
  )
}

export default App
