// Configuração do MES: de onde vêm os dados (bancada ou simulador) e o IP da CPU; o resto (rack, slot, DBs, escala,
// margem) fica em "Avançado", recolhido. Na bancada, o salvar acha os DBs pela assinatura (no servidor). Mais o estado
// do gateway, as falhas do simulador e o reinício do MES. O catálogo é da Loja.

import { useEffect, useState } from 'react';
import { useIdioma } from '../i18n/index.ts';
import { Aviso, Botao, Carregando, Cartao, Confirmacao, Entrada, FalhaAoCarregar, MensagemErro, Pagina, Selecao, Selo, api, erroDoCampo, numeroDe, useAcao, useDados } from '@aupro/interface';
import type { Configuracao as TipoConfiguracao } from '@aupro/interface';
import { useBancada } from '../bancada.ts';

type SaudeGateway = {
  driver: string;
  conectado: boolean;
  assinaturaOk: boolean;
  erro: string | null;
  config?: { ip: string; rack: number; slot: number; numeroDb: number; numeroDbProcesso: number | null };
};

/** Os campos ficam como texto (o que a pessoa digitou); viram número só ao salvar. */
type Form = { driver: TipoConfiguracao['driver']; ip: string; rack: string; slot: string; numeroDb: string; numeroDbProcesso: string; escalaSimulador: string; margemPrazoMin: string };
type CampoNumerico = 'rack' | 'slot' | 'numeroDb' | 'numeroDbProcesso' | 'escalaSimulador' | 'margemPrazoMin';

const formDe = (c: TipoConfiguracao): Form => ({
  driver: c.driver,
  ip: c.ip,
  rack: String(c.rack),
  slot: String(c.slot),
  numeroDb: String(c.numeroDb),
  numeroDbProcesso: c.numeroDbProcesso === null ? '' : String(c.numeroDbProcesso),
  escalaSimulador: String(c.escalaSimulador),
  margemPrazoMin: String(c.margemPrazoMin),
});

const corpoDe = (f: Form) => ({
  driver: f.driver,
  ip: f.ip.trim(),
  rack: numeroDe(f.rack),
  slot: numeroDe(f.slot),
  numeroDb: numeroDe(f.numeroDb),
  numeroDbProcesso: f.numeroDbProcesso.trim() === '' ? null : numeroDe(f.numeroDbProcesso),
  escalaSimulador: numeroDe(f.escalaSimulador),
  margemPrazoMin: numeroDe(f.margemPrazoMin),
});

const CAMPOS = ['driver', 'ip', 'rack', 'slot', 'numeroDb', 'numeroDbProcesso', 'escalaSimulador', 'margemPrazoMin'];
/** Campos da seção "Avançado": com erro em algum deles, a seção abre sozinha. */
const CAMPOS_AVANCADOS = ['rack', 'slot', 'numeroDb', 'numeroDbProcesso', 'escalaSimulador', 'margemPrazoMin'];

/** O que o PUT da configuração devolve: a configuração gravada e a procura dos DBs (só na bancada). */
type RespostaSalvar = {
  configuracao: Omit<TipoConfiguracao, 'inicioAula'>;
  procura: { mes: number | null; processo: number | null; erro: null | 'db_nao_encontrado' | 'sem_conexao' } | null;
};

export function Configuracao() {
  const { t } = useIdioma();
  const { dados, erro, recarregar } = useDados<TipoConfiguracao>('/api/admin/configuracao', ['reiniciado']);
  const gateway = useDados<SaudeGateway>('/api/admin/gateway', ['configuracao'], 3000);
  const [form, setForm] = useState<Form | null>(null);
  const acao = useAcao();
  const reinicio = useAcao();
  const [achados, setAchados] = useState<{ mes: number | null; processo: number | null } | null>(null);
  const [confirmando, setConfirmando] = useState(false);
  const [avancadoAberto, setAvancadoAberto] = useState(false);
  /** Aviso da procura dos DBs no último salvar (fica até o próximo salvar). */
  const [falhaProcura, setFalhaProcura] = useState<string | null>(null);
  const { bancada } = useBancada();

  // erro de validação num campo do "Avançado": abre a seção, para o campo com erro aparecer
  const erroAvancado = CAMPOS_AVANCADOS.some((k) => erroDoCampo(acao.erro, k, t));
  useEffect(() => {
    if (erroAvancado) setAvancadoAberto(true);
  }, [erroAvancado]);

  useEffect(() => {
    // só na primeira carga: uma recarga (aviso do servidor, conexão que voltou) não apaga o que está sendo digitado
    if (dados) setForm((f) => f ?? formDe(dados));
  }, [dados]);

  if (!form) return erro ? <FalhaAoCarregar erro={erro} tentar={recarregar} /> : <Carregando />;

  const numeroCampo = (k: CampoNumerico, rotulo: string, dica?: string) => (
    <Entrada
      rotulo={rotulo}
      type="number"
      inputMode="decimal"
      step="any"
      value={form[k]}
      onChange={(e) => setForm({ ...form, [k]: e.target.value })}
      dica={dica}
      erro={erroDoCampo(acao.erro, k, t)}
    />
  );

  const salvar = () =>
    acao.executar('salvar', async () => {
      setFalhaProcura(null);
      const r = await api<RespostaSalvar>('/api/admin/configuracao', { metodo: 'PUT', corpo: corpoDe(form) });
      // os números dos DBs podem ter vindo da procura: o formulário passa a mostrar o que foi gravado
      setForm(formDe({ ...r.configuracao, inicioAula: 0 }));
      setAchados(null);
      await recarregar();
      const p = r.procura;
      if (p?.erro) {
        setFalhaProcura(p.erro === 'db_nao_encontrado' ? t.configuracao.dbNaoEncontrado(r.configuracao.ip) : t.configuracao.cpuSemResposta(r.configuracao.ip));
        return;
      }
      return p && p.mes !== null ? t.configuracao.salvoComDbs(p.mes, p.processo) : t.configuracao.salvo;
    });

  const procurar = () =>
    acao.executar('procurar', async () => {
      setAchados(null);
      const r = await api<{ mes: number | null; processo: number | null }>('/api/admin/procurar-db', { corpo: corpoDe(form) });
      setAchados(r);
      // sobre o formulário de agora: a busca demora, e o que foi digitado enquanto isso continua valendo
      setForm((f) => f && { ...f, numeroDb: r.mes === null ? f.numeroDb : String(r.mes), numeroDbProcesso: r.processo === null ? f.numeroDbProcesso : String(r.processo) });
    });

  /** Volta a conexão com o CLP do formulário ao padrão da instalação (CPU da bancada); só vale depois de salvar. */
  const restaurar = () =>
    acao.executar('restaurar', async () => {
      const p = await api<Omit<TipoConfiguracao, 'inicioAula'>>('/api/admin/configuracao/padrao');
      setAchados(null);
      const d = formDe({ ...p, inicioAula: 0 });
      // só a conexão com o CLP: a escala do simulador e a margem de prazo ficam como estão
      setForm((f) => f && { ...d, escalaSimulador: f.escalaSimulador, margemPrazoMin: f.margemPrazoMin });
      return t.configuracao.restaurado;
    });

  const s7 = form.driver === 's7';
  const g = gateway.dados;
  return (
    <Pagina titulo={t.configuracao.titulo} subtitulo={t.configuracao.texto}>
      <Cartao>
        <form
          noValidate
          onSubmit={(e) => {
            e.preventDefault();
            void salvar();
          }}
        >
          <div className="campos largos">
            <Selecao rotulo={t.configuracao.driver} value={form.driver} onChange={(e) => setForm({ ...form, driver: e.target.value as Form['driver'] })} erro={erroDoCampo(acao.erro, 'driver', t)}>
              <option value="s7">{t.bancada.drivers.s7}</option>
              <option value="simulado">{t.bancada.drivers.simulado}</option>
            </Selecao>
            {s7 && <Entrada rotulo={t.configuracao.ip} value={form.ip} onChange={(e) => setForm({ ...form, ip: e.target.value })} inputMode="decimal" erro={erroDoCampo(acao.erro, 'ip', t)} />}
          </div>
          <MensagemErro erro={acao.erro} campos={CAMPOS} />
          {falhaProcura && <Aviso tom="ruim">{falhaProcura}</Aviso>}
          <div className="linha">
            <Botao type="submit" variante="primario" icone="certo" ocupado={acao.ocupado === 'salvar'}>
              {t.comum.salvar}
            </Botao>
          </div>
          <details className="avancado" open={avancadoAberto} onToggle={(e) => setAvancadoAberto(e.currentTarget.open)}>
            <summary>{t.configuracao.avancado}</summary>
            <p className="suave pequeno">{t.configuracao.avancadoDica}</p>
            <div className="campos largos">
              {s7 ? (
                <>
                  {numeroCampo('rack', t.configuracao.rack)}
                  {numeroCampo('slot', t.configuracao.slot)}
                  {numeroCampo('numeroDb', t.configuracao.numeroDb)}
                  {numeroCampo('numeroDbProcesso', t.configuracao.numeroDbProcesso, t.configuracao.numeroDbProcessoDica)}
                </>
              ) : (
                numeroCampo('escalaSimulador', t.configuracao.escala, t.configuracao.escalaDica)
              )}
              {numeroCampo('margemPrazoMin', t.configuracao.margem, t.configuracao.margemDica)}
            </div>
            {achados && (
              <Aviso tom="info">
                {t.configuracao.encontrados}: DB MES = {achados.mes ?? t.configuracao.naoEncontrado} · DB MB_Simulador = {achados.processo ?? t.configuracao.naoEncontrado}
              </Aviso>
            )}
            <div className="linha">
              {s7 && (
                <Botao ocupado={acao.ocupado === 'procurar'} onClick={procurar}>
                  {t.configuracao.procurar}
                </Botao>
              )}
              <Botao icone="repetir" ocupado={acao.ocupado === 'restaurar'} onClick={restaurar}>
                {t.configuracao.restaurar}
              </Botao>
            </div>
          </details>
        </form>
      </Cartao>

      <Cartao titulo={t.configuracao.gateway}>
        {g && !gateway.erro ? (
          <div className="linha">
            <Selo tom={g.conectado ? 'ok' : 'ruim'}>{g.conectado ? t.bancada.conectado : t.bancada.desconectado}</Selo>
            {g.conectado && <Selo tom={g.assinaturaOk ? 'ok' : 'ruim'}>{g.assinaturaOk ? t.configuracao.assinaturaOk : t.configuracao.assinaturaRuim}</Selo>}
            {g.conectado && g.assinaturaOk && bancada && (
              <Selo tom={bancada.clpVivo ? 'ok' : 'ruim'}>{bancada.clpVivo ? t.bancada.clpVivo : t.bancada.clpParado}</Selo>
            )}
            <Selo tom="neutro">{t.bancada.drivers[g.driver] ?? g.driver}</Selo>
            {g.driver === 's7' && g.config && (
              <span className="suave pequeno">
                {t.configuracao.conectandoEm} {g.config.ip} · rack {g.config.rack} · slot {g.config.slot} · DB MES {g.config.numeroDb}
                {g.config.numeroDbProcesso === null ? '' : ` · DB MB_Simulador ${g.config.numeroDbProcesso}`}
              </span>
            )}
            {g.erro && <span className="suave pequeno">{g.erro}</span>}
          </div>
        ) : gateway.erro ? (
          <MensagemErro erro={gateway.erro} />
        ) : (
          <Carregando />
        )}
      </Cartao>

      {/* só com o driver simulado em uso: falhas provocadas para a aula */}
      {bancada?.driver === 'simulado' && (
        <FalhasSimulador congelado={bancada.conectado && !bancada.clpVivo} alarmado={Boolean(bancada.alarme)} produzindo={bancada.opExecucao !== null && bancada.opExecucao !== 0} />
      )}

      <Cartao titulo={t.configuracao.reiniciar} className="perigo">
        <p className="suave">{t.configuracao.reiniciarTexto}</p>
        <MensagemErro erro={reinicio.erro} />
        <Botao variante="perigo" icone="repetir" onClick={() => setConfirmando(true)}>
          {t.configuracao.reiniciar}
        </Botao>
      </Cartao>
      <Confirmacao
        aberto={confirmando}
        titulo={`${t.configuracao.reiniciar}?`}
        texto={t.configuracao.reiniciarConfirma}
        confirmar={t.configuracao.reiniciar}
        perigo
        ocupado={reinicio.ocupado === 'reiniciar'}
        aoConfirmar={async () => {
          await reinicio.executar('reiniciar', async () => {
            await api('/api/admin/reiniciar', { corpo: {} });
            return t.configuracao.reiniciado;
          });
          setConfirmando(false);
        }}
        aoFechar={() => setConfirmando(false)}
      />
    </Pagina>
  );
}

function FalhasSimulador({ congelado, alarmado, produzindo }: { congelado: boolean; alarmado: boolean; produzindo: boolean }) {
  const { t } = useIdioma();
  const acao = useAcao();
  const falha = (f: 'congelar' | 'abortar' | 'alarme' | 'nenhuma') =>
    acao.executar(f, async () => {
      // o alarme simulado é o PSH-103 (código 2 da tabela ALARME do contrato do CLP)
      await api('/api/admin/simulador/falha', { corpo: f === 'alarme' ? { falha: f, alarme: 2 } : { falha: f } });
      return f === 'congelar' ? t.bancada.congelado : f === 'alarme' ? t.bancada.alarmado : f === 'nenhuma' ? t.bancada.normal : produzindo ? t.bancada.abortando : t.bancada.abortarArmado;
    });
  return (
    <Cartao titulo={t.bancada.simulador}>
      <p className="suave">{t.bancada.simuladorTexto}</p>
      {congelado && <Aviso tom="ruim">{t.bancada.congelado}</Aviso>}
      {alarmado && !congelado && <Aviso tom="ruim">{t.bancada.alarmado}</Aviso>}
      <MensagemErro erro={acao.erro} />
      <div className="falhas">
        <Botao icone="pausa" aria-pressed={congelado} ocupado={acao.ocupado === 'congelar'} disabled={congelado} onClick={() => falha('congelar')}>{t.bancada.falhaCongelar}</Botao>
        <Botao icone="raio" variante="perigo" ocupado={acao.ocupado === 'abortar'} disabled={congelado} onClick={() => falha('abortar')}>{t.bancada.falhaAbortar}</Botao>
        <Botao icone="alerta" aria-pressed={alarmado} ocupado={acao.ocupado === 'alarme'} disabled={congelado || alarmado} onClick={() => falha('alarme')}>{t.bancada.falhaAlarme}</Botao>
        <Botao icone="tocar" variante={congelado || alarmado ? 'primario' : undefined} ocupado={acao.ocupado === 'nenhuma'} onClick={() => falha('nenhuma')}>{t.bancada.falhaNenhuma}</Botao>
      </div>
    </Cartao>
  );
}
