import { useRef, useState } from 'react'
import { Clock3, Copy, Mail, MapPin, MessageCircle } from 'lucide-react'
import { contactConfig as config } from '../data/config'

export function Contact() {
  const [message, setMessage] = useState('Olá! Gostaria de saber mais sobre os cursos do Instituto Avançado de Matemática.')
  const [status, setStatus] = useState('')
  const field = useRef<HTMLTextAreaElement>(null)
  async function copyMessage() {
    try {
      await navigator.clipboard.writeText(message.trim())
      setStatus('Mensagem copiada.')
    } catch {
      field.current?.focus()
      field.current?.select()
      setStatus('Selecione a opção Copiar do seu dispositivo para copiar a mensagem.')
    }
  }
  return <section id="contato" tabIndex={-1} className="contact-section">
    <div className="container-shell info-grid">
      <div><h2>Contato</h2><dl className="contact-list">
        <div><Mail/><dt>E-mail</dt><dd>{config.email ? <a href={'mailto:' + config.email}>{config.email}</a> : 'A informar'}</dd></div>
        <div><Clock3/><dt>Horário de atendimento</dt><dd>{config.hours || 'A informar'}</dd></div>
        <div><MapPin/><dt>Localização</dt><dd>{config.location || 'A informar'}</dd></div>
      </dl></div>
      <div className="panel message-panel"><h3><MessageCircle/> WhatsApp</h3>
        <p>{config.whatsapp ? 'Prepare sua mensagem para conversar com a secretaria.' : 'O número institucional ainda não foi informado. Você pode preparar e copiar sua mensagem.'}</p>
        <label htmlFor="mensagem">Sua mensagem</label>
        <textarea id="mensagem" ref={field} rows={3} maxLength={2000} value={message} onChange={e => {setMessage(e.target.value); setStatus('')}}/>
        {config.whatsapp && message.trim() ? <a className="btn primary" target="_blank" rel="noreferrer" href={'https://wa.me/' + config.whatsapp + '?text=' + encodeURIComponent(message.trim())}>Abrir WhatsApp</a> :
          <button className="btn primary" disabled={!message.trim()} onClick={copyMessage}><Copy size={17}/>Copiar mensagem</button>}
        <span className="feedback" role="status">{status}</span>
      </div>
    </div>
  </section>
}
