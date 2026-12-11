import json
import csv
import shutil
from pathlib import Path
from collections import Counter
from datetime import datetime

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.spinner import Spinner
from kivy.core.window import Window

VERSAO = "5.0"
NOMES = {"J": "JOGADOR", "B": "BANCA", "E": "EMPATE"}


def agora():
    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")


class BacBoApp(App):
    title = "BAC BO ANALYTICS 5.0"

    def build(self):
        self.base = Path(self.user_data_dir)
        self.arquivo = self.base / "bacbo_historico.json"
        self.historico, self.sessoes, self.ativa = self.carregar()
        self.guardar()
        Window.clearcolor = (0.055, 0.075, 0.11, 1)

        raiz = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        titulo = Label(
            text="[b]BAC BO ANALYTICS 5.0[/b]",
            markup=True, font_size="23sp", size_hint_y=None,
            height=dp(48), color=(0.35, 0.82, 1, 1)
        )
        raiz.add_widget(titulo)

        self.sessao_label = Label(
            text="", font_size="14sp", size_hint_y=None, height=dp(32),
            color=(0.88, 0.92, 1, 1)
        )
        raiz.add_widget(self.sessao_label)

        scroll = ScrollView()
        conteudo = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, padding=(0, 0, 0, dp(8)))
        conteudo.bind(minimum_height=conteudo.setter("height"))

        botoes = [
            ("REGISTAR JOGADOR", lambda *_: self.registar("J")),
            ("REGISTAR BANCA", lambda *_: self.registar("B")),
            ("REGISTAR EMPATE", lambda *_: self.registar("E")),
            ("ESTATÍSTICAS", lambda *_: self.mostrar(self.texto_estatisticas())),
            ("DESFAZER ÚLTIMO", lambda *_: self.desfazer()),
            ("NOVA SESSÃO", lambda *_: self.nova_sessao_popup()),
            ("CONSULTAR SESSÕES", lambda *_: self.consultar_sessoes()),
            ("COMPARAR SESSÕES", lambda *_: self.comparar()),
            ("GRÁFICOS", lambda *_: self.graficos()),
            ("EXPORTAR CSV", lambda *_: self.exportar_csv()),
            ("BACKUP JSON", lambda *_: self.backup()),
            ("RESTAURAR BACKUP", lambda *_: self.selecionar_backup()),
            ("RELATÓRIO TXT", lambda *_: self.relatorio()),
            ("MUDAR SESSÃO", lambda *_: self.mudar_sessao()),
            ("RENOMEAR SESSÃO", lambda *_: self.renomear_sessao()),
            ("HISTÓRICO RECENTE", lambda *_: self.historico_recente()),
        ]
        for texto, acao in botoes:
            b = Button(text=texto, size_hint_y=None, height=dp(58),
                       background_normal="", background_color=(0.12, 0.28, 0.43, 1),
                       color=(1, 1, 1, 1), font_size="13sp")
            b.bind(on_release=acao)
            conteudo.add_widget(b)

        scroll.add_widget(conteudo)
        raiz.add_widget(scroll)

        nota = Label(
            text="As frequências passadas não preveem a próxima rodada.",
            font_size="11sp", size_hint_y=None, height=dp(30),
            color=(0.7, 0.75, 0.82, 1)
        )
        raiz.add_widget(nota)
        self.atualizar_cabecalho()
        return raiz

    def carregar(self):
        historico, sessoes, ativa = [], [], None
        if self.arquivo.exists():
            try:
                dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
                if isinstance(dados, list):
                    for item in dados:
                        if isinstance(item, str) and item in NOMES:
                            historico.append({"resultado": item, "data_hora": "Registo antigo (sem data)", "sessao_id": "anterior"})
                        elif isinstance(item, dict) and item.get("resultado") in NOMES:
                            historico.append({
                                "resultado": item["resultado"],
                                "data_hora": item.get("data_hora", "Registo antigo (sem data)"),
                                "sessao_id": item.get("sessao_id", "anterior")
                            })
                elif isinstance(dados, dict):
                    for item in dados.get("historico", []):
                        if isinstance(item, dict) and item.get("resultado") in NOMES:
                            historico.append({
                                "resultado": item["resultado"],
                                "data_hora": item.get("data_hora", "Sem data"),
                                "sessao_id": item.get("sessao_id", "anterior")
                            })
                    sessoes = [s for s in dados.get("sessoes", []) if isinstance(s, dict) and s.get("id")]
                    ativa = dados.get("sessao_ativa")
            except (OSError, json.JSONDecodeError):
                self.aviso("Não foi possível ler o histórico existente.")
        ids = {s["id"] for s in sessoes}
        if any(x["sessao_id"] == "anterior" for x in historico) and "anterior" not in ids:
            sessoes.insert(0, {"id": "anterior", "nome": "Histórico anterior", "data_inicio": "Antes da versão 4.0"})
        if not sessoes:
            sessoes = [{"id": "sessao_1", "nome": "Sessão 1", "data_inicio": agora()}]
            ativa = "sessao_1"
        if ativa not in {s["id"] for s in sessoes}:
            ativa = sessoes[-1]["id"]
        ids = {s["id"] for s in sessoes}
        for item in historico:
            if item["sessao_id"] not in ids:
                item["sessao_id"] = "anterior"
        if any(x["sessao_id"] == "anterior" for x in historico) and "anterior" not in ids:
            sessoes.insert(0, {"id": "anterior", "nome": "Histórico anterior", "data_inicio": "Registos antigos"})
        return historico, sessoes, ativa

    def guardar(self):
        dados = {"versao": VERSAO, "historico": self.historico,
                 "sessoes": self.sessoes, "sessao_ativa": self.ativa}
        temp = self.arquivo.with_suffix(".tmp")
        temp.write_text(json.dumps(dados, ensure_ascii=False, indent=4), encoding="utf-8")
        temp.replace(self.arquivo)

    def nome_sessao(self, sid):
        for s in self.sessoes:
            if s["id"] == sid:
                return s.get("nome", "Sessão sem nome")
        return "Sessão desconhecida"

    def da_sessao(self, sid):
        return [x for x in self.historico if x.get("sessao_id") == sid]

    def atualizar_cabecalho(self):
        if hasattr(self, "sessao_label"):
            self.sessao_label.text = "Sessão ativa: " + self.nome_sessao(self.ativa)

    def aviso(self, mensagem, titulo="BAC BO ANALYTICS"):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=mensagem, halign="left", valign="middle"))
        b = Button(text="OK", size_hint_y=None, height=dp(44))
        box.add_widget(b)
        pop = Popup(title=titulo, content=box, size_hint=(0.9, 0.42))
        b.bind(on_release=pop.dismiss)
        pop.open()

    def mostrar(self, mensagem, titulo="BAC BO ANALYTICS 5.0"):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        scroll = ScrollView()
        lab = Label(text=mensagem, size_hint_y=None, halign="left", valign="top",
                    font_size="14sp", color=(0.1, 0.12, 0.16, 1))
        lab.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        lab.bind(texture_size=lambda inst, size: setattr(inst, "height", size[1] + dp(20)))
        scroll.add_widget(lab)
        box.add_widget(scroll)
        b = Button(text="FECHAR", size_hint_y=None, height=dp(44))
        box.add_widget(b)
        pop = Popup(title=titulo, content=box, size_hint=(0.94, 0.82))
        b.bind(on_release=pop.dismiss)
        pop.open()

    def registar(self, codigo):
        momento = agora()
        self.historico.append({"resultado": codigo, "data_hora": momento, "sessao_id": self.ativa})
        self.guardar()
        self.mostrar("Resultado guardado!\n" + momento + "\n\n" + self.texto_estatisticas())

    def bloco_estatisticas(self, registos, titulo):
        total = len(registos)
        cont = Counter(x["resultado"] for x in registos)
        linhas = [titulo, "Total de rodadas: " + str(total)]
        for cod, nome in NOMES.items():
            qtd = cont[cod]
            pct = qtd / total * 100 if total else 0
            linhas.append(f"{nome}: {qtd} ({pct:.2f}%)")
        return "\n".join(linhas)

    def texto_estatisticas(self):
        atual = self.da_sessao(self.ativa)
        partes = [
            "BAC BO ANALYTICS 5.0",
            "SESSÃO ATIVA: " + self.nome_sessao(self.ativa),
            self.bloco_estatisticas(self.historico, "HISTÓRICO GERAL"),
            self.bloco_estatisticas(atual, "SESSÃO ATUAL"),
            self.bloco_estatisticas(self.historico[-20:], "ÚLTIMAS 20 RODADAS")
        ]
        if atual:
            ultimo = atual[-1]["resultado"]
            seq = 0
            for x in reversed(atual):
                if x["resultado"] == ultimo:
                    seq += 1
                else:
                    break
            partes.append("ÚLTIMO RESULTADO: " + NOMES[ultimo] + " | Sequência: " + str(seq))
        partes.append("ÚLTIMOS 5 REGISTOS")
        for x in self.historico[-5:]:
            partes.append(f'{NOMES[x["resultado"]]} - {x.get("data_hora", "Sem data")} - {self.nome_sessao(x.get("sessao_id"))}')
        partes.append("\nNota: frequências passadas não preveem a próxima rodada.")
        return "\n\n".join(partes)

    def desfazer(self):
        indice = next((i for i in range(len(self.historico)-1, -1, -1)
                       if self.historico[i].get("sessao_id") == self.ativa), None)
        if indice is None:
            self.aviso("Esta sessão ainda não tem registos.")
            return
        removido = self.historico.pop(indice)
        self.guardar()
        self.aviso("Último registo removido: " + NOMES[removido["resultado"]])

    def pedir_texto(self, titulo, dica, callback):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        entrada = TextInput(hint_text=dica, multiline=False, size_hint_y=None, height=dp(48))
        box.add_widget(entrada)
        linha = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        cancelar = Button(text="CANCELAR")
        confirmar = Button(text="CONFIRMAR")
        linha.add_widget(cancelar); linha.add_widget(confirmar); box.add_widget(linha)
        pop = Popup(title=titulo, content=box, size_hint=(0.9, 0.34))
        cancelar.bind(on_release=pop.dismiss)
        def ok(*_):
            valor = entrada.text.strip()
            pop.dismiss()
            if valor:
                callback(valor)
        confirmar.bind(on_release=ok)
        pop.open()

    def nova_sessao_popup(self):
        def criar(nome):
            sid = datetime.now().strftime("sessao_%Y%m%d%H%M%S%f")
            self.sessoes.append({"id": sid, "nome": nome, "data_inicio": agora()})
            self.ativa = sid
            self.guardar()
            self.atualizar_cabecalho()
            self.aviso("Nova sessão iniciada: " + nome)
        self.pedir_texto("NOVA SESSÃO", "Nome da nova sessão", criar)

    def lista_sessoes(self, titulo, callback):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        scroll = ScrollView()
        lista = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        lista.bind(minimum_height=lista.setter("height"))
        for s in self.sessoes:
            b = Button(text=s.get("nome", "Sem nome") + "  (" + s.get("data_inicio", "Sem data") + ")",
                       size_hint_y=None, height=dp(52))
            b.bind(on_release=lambda btn, sess=s: (pop.dismiss(), callback(sess)))
            lista.add_widget(b)
        scroll.add_widget(lista); box.add_widget(scroll)
        fechar = Button(text="FECHAR", size_hint_y=None, height=dp(44))
        box.add_widget(fechar)
        pop = Popup(title=titulo, content=box, size_hint=(0.94, 0.75))
        fechar.bind(on_release=pop.dismiss)
        pop.open()

    def consultar_sessoes(self):
        self.lista_sessoes("CONSULTAR SESSÃO", self.detalhe_sessao)

    def detalhe_sessao(self, s):
        reg = self.da_sessao(s["id"])
        texto = "SESSÃO: " + s.get("nome", "Sem nome") + "\nInício: " + s.get("data_inicio", "Sem data")
        texto += "\n\n" + self.bloco_estatisticas(reg, "ESTATÍSTICAS") + "\n\nREGISTOS"
        for i, x in enumerate(reg, 1):
            texto += f'\n{i}. {NOMES[x["resultado"]]} - {x.get("data_hora", "Sem data")}'
        self.mostrar(texto)

    def comparar(self):
        if len(self.sessoes) < 2:
            self.aviso("Precisas de pelo menos duas sessões.")
            return
        partes = ["COMPARAÇÃO DE SESSÕES"]
        for s in self.sessoes:
            partes.append("\nSESSÃO: " + s.get("nome", "Sem nome"))
            partes.append(self.bloco_estatisticas(self.da_sessao(s["id"]), "RESULTADOS"))
        self.mostrar("\n\n".join(partes))

    def graficos(self):
        reg = self.historico
        total = len(reg)
        if not total:
            self.aviso("Ainda sem resultados.")
            return
        cont = Counter(x["resultado"] for x in reg)
        linhas = ["GRÁFICO ESTATÍSTICO — HISTÓRICO GERAL"]
        for cod, nome in NOMES.items():
            pct = cont[cod] / total * 100
            barras = "#" * round(pct / 100 * 30)
            linhas.append(f"{nome:8} | {barras:<30} {pct:6.2f}% ({cont[cod]})")
        linhas.append("\nAs barras mostram frequências passadas, não previsões.")
        self.mostrar("\n".join(linhas))

    def caminho_saida(self, prefixo, ext):
        marca = datetime.now().strftime("%Y%m%d_%H%M%S")
        return self.base / f"{prefixo}_{marca}.{ext}"

    def exportar_csv(self):
        destino = self.caminho_saida("bacbo_historico", "csv")
        with destino.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Numero", "Resultado", "Data e hora", "Sessao"])
            for i, x in enumerate(self.historico, 1):
                w.writerow([i, NOMES[x["resultado"]], x.get("data_hora", "Sem data"),
                            self.nome_sessao(x.get("sessao_id"))])
        self.aviso("CSV criado na pasta privada da aplicação:\n" + str(destino))

    def backup(self):
        if not self.arquivo.exists():
            self.aviso("Ainda não existe histórico.")
            return
        destino = self.caminho_saida("bacbo_backup", "json")
        shutil.copy2(self.arquivo, destino)
        self.aviso("Cópia de segurança criada:\n" + str(destino))

    def selecionar_backup(self):
        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(8))
        chooser = FileChooserListView(path=str(self.base), filters=["*.json"], size_hint=(1, 1))
        box.add_widget(chooser)
        linha = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        cancelar = Button(text="CANCELAR")
        restaurar = Button(text="RESTAURAR")
        linha.add_widget(cancelar); linha.add_widget(restaurar); box.add_widget(linha)
        pop = Popup(title="ESCOLHER BACKUP JSON", content=box, size_hint=(0.96, 0.88))
        cancelar.bind(on_release=pop.dismiss)
        def fazer(*_):
            if not chooser.selection:
                self.aviso("Seleciona primeiro um ficheiro JSON.")
                return
            caminho = Path(chooser.selection[0])
            pop.dismiss()
            self.restaurar(caminho)
        restaurar.bind(on_release=fazer)
        pop.open()

    def restaurar(self, caminho):
        try:
            dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
            if not isinstance(dados, dict) or not isinstance(dados.get("historico"), list):
                raise ValueError("Formato de backup inválido.")
            novo_h = [x for x in dados["historico"] if isinstance(x, dict) and x.get("resultado") in NOMES]
            novas_s = [s for s in dados.get("sessoes", []) if isinstance(s, dict) and s.get("id")]
            ids = {s["id"] for s in novas_s}
            for x in novo_h:
                x.setdefault("data_hora", "Sem data")
                if x.get("sessao_id") not in ids:
                    x["sessao_id"] = "anterior"
            if any(x["sessao_id"] == "anterior" for x in novo_h) and "anterior" not in ids:
                novas_s.insert(0, {"id": "anterior", "nome": "Histórico anterior", "data_inicio": "Registos restaurados"})
            if not novas_s:
                novas_s = [{"id": "sessao_1", "nome": "Sessão 1", "data_inicio": agora()}]
            nova_ativa = dados.get("sessao_ativa")
            if nova_ativa not in {s["id"] for s in novas_s}:
                nova_ativa = novas_s[-1]["id"]
            self.historico, self.sessoes, self.ativa = novo_h, novas_s, nova_ativa
            self.guardar()
            self.atualizar_cabecalho()
            self.aviso("Backup restaurado com sucesso!")
        except (OSError, json.JSONDecodeError, ValueError) as e:
            self.aviso("Não foi possível restaurar: " + str(e))

    def relatorio(self):
        destino = self.caminho_saida("bacbo_relatorio", "txt")
        linhas = [f"BAC BO ANALYTICS {VERSAO}", "Criado em: " + agora(), "=" * 42]
        conjuntos = [("HISTÓRICO GERAL", self.historico)] + [
            ("SESSÃO: " + s.get("nome", "Sem nome"), self.da_sessao(s["id"])) for s in self.sessoes
        ]
        for titulo, reg in conjuntos:
            total = len(reg); cont = Counter(x["resultado"] for x in reg)
            linhas += ["", titulo, f"Total de rodadas: {total}"]
            for cod, nome in NOMES.items():
                qtd = cont[cod]; pct = qtd / total * 100 if total else 0
                linhas.append(f"{nome}: {qtd} ({pct:.2f}%)")
            for x in reg:
                linhas.append(f'{x.get("data_hora", "Sem data")} - {NOMES[x["resultado"]]}')
        linhas += ["", "Nota: estatísticas passadas não preveem resultados futuros."]
        destino.write_text("\n".join(linhas), encoding="utf-8")
        self.aviso("Relatório TXT criado na pasta privada da aplicação:\n" + str(destino))

    def mudar_sessao(self):
        def escolher(s):
            self.ativa = s["id"]
            self.guardar()
            self.atualizar_cabecalho()
            self.aviso("Sessão ativa: " + s.get("nome", "Sem nome"))
        self.lista_sessoes("MUDAR SESSÃO ATIVA", escolher)

    def renomear_sessao(self):
        def escolher(s):
            def renomear(novo):
                s["nome"] = novo
                self.guardar()
                self.atualizar_cabecalho()
                self.aviso("Sessão renomeada.")
            self.pedir_texto("RENOMEAR SESSÃO", "Novo nome", renomear)
        self.lista_sessoes("ESCOLHER SESSÃO", escolher)

    def historico_recente(self):
        linhas = ["ÚLTIMOS REGISTOS"]
        for x in self.historico[-30:]:
            linhas.append(f'{x.get("data_hora", "Sem data")} | {NOMES[x["resultado"]]} | {self.nome_sessao(x.get("sessao_id"))}')
        if not self.historico:
            linhas.append("Ainda não existem registos.")
        self.mostrar("\n".join(linhas))


if __name__ == "__main__":
    BacBoApp().run()
