import streamlit as st
import sqlite3
from datetime import datetime

# ==========================================
# 1. CONFIGURAÇÕES DA PADARIA (EDITE AQUI)
# ==========================================
NOME_LOJA = "Padaria Nova"
SENHA_LOJA = "1234"       # Senha para abrir o painel da cozinha
TAXA_ENTREGA = 5.00       # Valor cobrado se o cliente escolher Entrega

CARDAPIO = {
    "🥖 Pães e Lanches": {
        "Pão Francês (Unidade)": 1.00,
        "Pão na Chapa com Manteiga": 4.50,
        "Pão com Ovo e Queijo": 8.50,
        "Misto Quente": 9.00,
        "Bauru Especial": 12.00,
    },
    "🥐 Salgados e Bolos": {
        "Coxinha de Frango": 6.50,
        "Pão de Queijo Grande": 5.00,
        "Esfiha de Carne": 6.50,
        "Fatia de Bolo de Cenoura": 7.50,
        "Fatia de Bolo de Chocolate": 8.00,
    },
    "☕ Bebidas": {
        "Café Expresso / Coado": 4.00,
        "Café com Leite": 5.50,
        "Suco de Laranja Natural": 8.00,
        "Refrigerante Lata": 6.00,
    }
}

# ==========================================
# 2. BANCO DE DADOS
# ==========================================
def conectar():
    conn = sqlite3.connect("padaria_dados.db", check_same_thread=False)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hora TEXT,
            cliente TEXT,
            tipo_entrega TEXT,
            endereco TEXT,
            itens TEXT,
            pagamento TEXT,
            observacao TEXT,
            total TEXT,
            status TEXT
        )"""
    )
    return conn

def salvar_pedido(cliente, tipo_entrega, endereco, itens, pagamento, observacao, total):
    conn = conectar()
    hora_atual = datetime.now().strftime("%H:%M")
    conn.execute(
        """INSERT INTO pedidos 
           (hora, cliente, tipo_entrega, endereco, itens, pagamento, observacao, total, status) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (hora_atual, cliente, tipo_entrega, endereco, itens, pagamento, observacao, total, "🟡 Novo"),
    )
    conn.commit()
    conn.close()

def atualizar_status(pedido_id, novo_status):
    conn = conectar()
    conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    conn.commit()
    conn.close()

def excluir_pedido(pedido_id):
    conn = conectar()
    conn.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))
    conn.commit()
    conn.close()

# ==========================================
# 3. MEMÓRIA DO CARRINHO
# ==========================================
if "carrinho" not in st.session_state:
    st.session_state.carrinho = {}  # Ex: {"Misto Quente": {"preco": 9.0, "qtd": 2}}

def adicionar_ao_carrinho(produto, preco, qtd):
    if produto in st.session_state.carrinho:
        st.session_state.carrinho[produto]["qtd"] += qtd
    else:
        st.session_state.carrinho[produto] = {"preco": preco, "qtd": qtd}

def remover_do_carrinho(produto):
    if produto in st.session_state.carrinho:
        del st.session_state.carrinho[produto]

def limpar_carrinho():
    st.session_state.carrinho = {}

# ==========================================
# 4. INTERFACE VISUAL (WEB)
# ==========================================
st.set_page_config(page_title=NOME_LOJA, page_icon="🥖", layout="centered")
st.title(f"🥖 {NOME_LOJA}")
st.caption("Escolha seus produtos, adicione ao carrinho e envie seu pedido!")

aba_cliente, aba_loja = st.tabs(["🛒 Cardápio & Carrinho", "🔐 Painel da Padaria"])

# --- ABA 1: VISÃO DO CLIENTE ---
with aba_cliente:
    # 1. Escolha dos produtos e botão de adicionar
    st.subheader("1. Escolha os Produtos")
    for categoria, produtos in CARDAPIO.items():
        with st.expander(categoria, expanded=True):
            for produto, preco in produtos.items():
                col1, col2, col3 = st.columns([3, 1, 1.3])
                with col1:
                    preco_fmt = f"R$ {preco:.2f}".replace(".", ",")
                    st.write(f"**{produto}** — {preco_fmt}")
                with col2:
                    qtd = st.number_input("Qtd", min_value=1, max_value=30, value=1, key=f"qtd_{produto}", label_visibility="collapsed")
                with col3:
                    if st.button("➕ Add", key=f"add_{produto}", use_container_width=True):
                        adicionar_ao_carrinho(produto, preco, qtd)
                        st.toast(f"{qtd}x {produto} adicionado ao carrinho!", icon="🛒")

    st.divider()

    # 2. Exibição do Carrinho
    st.subheader("2. Seu Carrinho")
    
    if not st.session_state.carrinho:
        st.info("Seu carrinho está vazio. Clique em '➕ Add' nos produtos acima.")
    else:
        subtotal = 0.0
        with st.container(border=True):
            for prod, dados in list(st.session_state.carrinho.items()):
                item_total = dados["preco"] * dados["qtd"]
                subtotal += item_total
                
                c_item, c_val, c_rem = st.columns([3, 1.5, 0.8])
                with c_item:
                    st.write(f"**{dados['qtd']}x** {prod}")
                with c_val:
                    st.write(f"R$ {item_total:.2f}".replace(".", ","))
                with c_rem:
                    if st.button("🗑️", key=f"rem_{prod}", help="Remover item"):
                        remover_do_carrinho(prod)
                        st.rerun()

            if st.button("🧹 Esvaziar Carrinho", type="secondary"):
                limpar_carrinho()
                st.rerun()

        # 3. Dados de Entrega e Envio para o Sistema
        st.subheader("3. Finalizar Pedido")
        cliente = st.text_input("Seu Nome:", placeholder="Ex: Maria Souza")
        
        taxa_txt = f"R$ {TAXA_ENTREGA:.2f}".replace(".", ",")
        tipo_entrega = st.radio(
            "Como deseja receber?",
            ["Retirar na Padaria (Grátis)", f"Entrega em Casa (+ {taxa_txt})"],
            horizontal=True
        )

        endereco = ""
        if "Entrega" in tipo_entrega:
            endereco = st.text_input("Endereço Completo:", placeholder="Ex: Rua das Flores, 120 - Centro")

        pagamento = st.selectbox("Forma de Pagamento:", ["Pix", "Cartão de Crédito/Débito", "Dinheiro"])
        observacao = st.text_input("Observação (Opcional):", placeholder="Ex: Pão bem assado, troco para R$ 50...")

        valor_frete = TAXA_ENTREGA if "Entrega" in tipo_entrega else 0.0
        total_final = subtotal + valor_frete

        subtotal_txt = f"R$ {subtotal:.2f}".replace(".", ",")
        frete_txt = f"R$ {valor_frete:.2f}".replace(".", ",")
        total_txt = f"R$ {total_final:.2f}".replace(".", ",")

        st.write(f"Subtotal: **{subtotal_txt}** | Entrega: **{frete_txt}**")
        st.markdown(f"### Total: `{total_txt}`")

        if st.button("✅ Mandar Pedido para o Sistema", type="primary", use_container_width=True):
            if not cliente.strip():
                st.warning("Por favor, digite seu nome.")
            elif "Entrega" in tipo_entrega and not endereco.strip():
                st.warning("Por favor, informe o endereço de entrega.")
            else:
                lista_itens = [f"{d['qtd']}x {p}" for p, d in st.session_state.carrinho.items()]
                itens_str = ", ".join(lista_itens)
                tipo_curto = "🛵 Entrega" if "Entrega" in tipo_entrega else "🏪 Retirada"
                
                salvar_pedido(cliente.strip(), tipo_curto, endereco.strip(), itens_str, pagamento, observacao.strip(), total_txt)
                limpar_carrinho()
                st.success(f"Pedido enviado para o sistema, {cliente}! Já estamos preparando.")

# --- ABA 2: VISÃO DA LOJA (COM SENHA) ---
with aba_loja:
    senha_digitada = st.text_input("Senha da padaria:", type="password")

    if senha_digitada == SENHA_LOJA:
        col_titulo, col_btn = st.columns([3, 1])
        with col_titulo:
            st.subheader("Pedidos Recebidos")
        with col_btn:
            if st.button("🔄 Atualizar"):
                st.rerun()

        conn = conectar()
        pedidos = conn.execute(
            "SELECT id, hora, cliente, tipo_entrega, endereco, itens, pagamento, observacao, total, status FROM pedidos ORDER BY id DESC"
        ).fetchall()
        conn.close()

        if not pedidos:
            st.info("Nenhum pedido no momento.")
        else:
            for p in pedidos:
                p_id, p_hora, p_cliente, p_tipo, p_end, p_itens, p_pag, p_obs, p_total, p_status = p
                
                with st.container(border=True):
                    st.markdown(f"### #{p_id} — {p_cliente} `({p_hora})` | {p_tipo} | **{p_status}**")
                    if p_end:
                        st.write(f"📍 **Endereço:** {p_end}")
                    st.write(f"🛒 **Itens:** {p_itens}")
                    if p_obs:
                        st.write(f"📝 **Obs:** {p_obs}")
                    st.write(f"💳 **Pagamento:** {p_pag} | 💰 **Total:** **{p_total}**")

                    c1, c2, c3 = st.columns(3)
                    with c1:
                        if st.button("👨‍🍳 Preparando", key=f"prep_{p_id}"):
                            atualizar_status(p_id, "🔵 Preparando")
                            st.rerun()
                    with c2:
                        if st.button("✅ Pronto / Saiu", key=f"conc_{p_id}"):
                            atualizar_status(p_id, "🟢 Pronto")
                            st.rerun()
                    with c3:
                        if st.button("🗑️ Excluir", key=f"del_{p_id}"):
                            excluir_pedido(p_id)
                            st.rerun()
    elif senha_digitada != "":
        st.error("Senha incorreta.")