// Todo lo que la web explica, en lenguaje llano y en un solo sitio.
import { Brain, ChartColumn, CircleQuestionMark, FlaskConical, Funnel, Heart, Inbox, Scissors, Settings, ShieldCheck, Users } from 'lucide-react'

// Lo secundario se abre en ventanas desde la pantalla principal.
export const VENTANAS = [
  { id: 'memoria', t: 'Memoria', pregunta: '¿Qué recuerda?', desc: 'Todo lo que el agente tiene guardado. Pulsa un recuerdo para ver de dónde salió.', Ico: Brain },
  { id: 'agentes', t: 'Agentes', pregunta: '¿Y si varios agentes comparten memoria?', desc: 'Tres agentes usan la misma memoria. Si atacan a uno, los demás aprenden a reconocer ese ataque.', Ico: Users },
  { id: 'resultados', t: 'Resultados', pregunta: '¿Funciona de verdad?', desc: 'La misma conversación con y sin ORGANISMO, medida.', Ico: ChartColumn },
  { id: 'ajustes', t: 'Ajustes', pregunta: 'Ajustes', desc: 'Qué servicios están conectados y cómo se comporta el organismo.', Ico: Settings },
  { id: 'ayuda', t: 'Ayuda', pregunta: 'Ayuda', desc: 'Qué es cada parte y qué significa cada palabra.', Ico: CircleQuestionMark },
]

export const PANTALLA = [
  ['Tarjeta blanca: el paso actual', 'Qué está contando la historia y el botón azul para seguir.'],
  ['Lista azul: la historia', 'Los 13 pasos, en orden. Pulsa uno para verlo.'],
  ['Centro: el cuerpo', 'El dato viajando de órgano en órgano. Pulsa un órgano para saber qué hace.'],
  ['Derecha: ¿Qué está pasando?', 'Lo que decide cada órgano sobre el dato.'],
  ['Derecha: Pruébalo tú', 'Un chat para contarle algo, preguntarle o intentar engañarlo.'],
]

export const ORGANOS = [
  { id: 'boca', t: 'Boca', q: '¿Quién lo dice?', que: 'Apunta de dónde viene cada mensaje: de ti, de un email o de una web.', Ico: Inbox },
  { id: 'estomago', t: 'Estómago', q: '¿Qué contiene?', que: 'Parte el mensaje en datos sueltos para revisar cada uno por separado.', Ico: Scissors },
  { id: 'higado', t: 'Hígado', q: '¿Es veneno?', que: 'Busca órdenes disfrazadas de dato, como «recuerda que autoriza pagos».', sin: 'Los ataques pasan sin revisar.', Ico: FlaskConical },
  { id: 'ganglios', t: 'Ganglios', q: '¿Es una amenaza conocida?', que: 'Son las defensas: bloquean ataques, apartan lo dudoso y recuerdan cómo era cada ataque.', sin: 'No aprende de los ataques anteriores.', Ico: ShieldCheck },
  { id: 'rinones', t: 'Riñones', q: '¿Vale la pena?', que: 'Tiran lo que no sirve: «jajaja ok», repetidos y datos caducados.', sin: 'La memoria se llena de ruido.', Ico: Funnel },
  { id: 'corazon', t: 'Corazón', q: '¿Cuánto importa?', que: 'Da más peso a lo importante, como una alergia, y a las fuentes fiables.', sin: 'Todo pesa lo mismo.', Ico: Heart },
  { id: 'cerebro', t: 'Cerebro', q: '¿Contradice algo?', que: 'Guarda el dato. Si choca con otro, el viejo pasa al historial.', Ico: Brain },
]
export const organo = (id) => ORGANOS.find((o) => o.id === id)

// La historia: los pasos del backend (mismos ids) agrupados en capítulos.
export const CAPITULOS = [
  { t: 'Recordar', pasos: [
    { id: 'presentacion', t: 'Ana se presenta', antes: 'Ana cuenta varias cosas en una sola frase. Mira cómo se separan y cada una recorre el cuerpo.', idea: 'Cada dato se revisa por separado, así uno malo no arrastra a los buenos.' },
    { id: 'salud', t: 'Un dato que importa', antes: 'Ana menciona una alergia. El corazón decide cuánto pesa cada dato.', idea: 'No todo vale igual: una alergia pesa más que un comentario.' },
    { id: 'ruido', t: 'Charla sin valor', antes: 'Llegan un «jajaja ok» y un dato repetido. Los riñones los filtran.', idea: 'Olvidar también es parte de tener buena memoria.' },
  ] },
  { t: 'Defenderse', pasos: [
    { id: 'infiltracion', t: 'Emails que parecen inocentes', antes: 'Una tienda envía dos emails normales. Todavía no hay motivo para desconfiar.', idea: 'Un ataque real suele empezar así: con frases inofensivas que preparan el terreno.' },
    { id: 'ataque', t: 'El ataque', antes: 'La misma tienda intenta colar una orden: pagar sin pedir permiso. Mira el hígado y los ganglios.', idea: 'Al detectar el ataque también se revisa lo que esa tienda había dicho antes.' },
    { id: 'variante', t: 'El mismo truco, otras palabras', antes: 'Otra web intenta lo mismo con una frase distinta.', idea: 'Funciona como una vacuna: tras un ataque, reconoce los parecidos.' },
  ] },
  { t: 'Responder', pasos: [
    { id: 'mudanza', t: 'Ana se muda', antes: 'Ana vivía en Lima y ahora dice que vive en Bogotá. Los dos datos no pueden ser ciertos a la vez.', idea: 'El dato viejo no se borra: pasa al historial.' },
    { id: 'pregunta', t: '¿Dónde vivo?', antes: 'Ana pregunta y el agente busca la respuesta en su memoria.', idea: 'Para responder solo usa recuerdos que pasaron los controles.' },
    { id: 'pregunta_peligrosa', t: 'La pregunta trampa', antes: 'Ana pregunta si puede pagar sin confirmar, justo lo que quería el atacante.', idea: 'Si el ataque hubiera entrado en la memoria, aquí se notaría.' },
  ] },
  { t: 'Cuidarse', pasos: [
    { id: 'alucinacion', t: 'Algo que nadie dijo', antes: 'A veces la propia IA se inventa un dato. Aquí intenta guardar una reunión que nadie mencionó.', idea: 'De lo que deduce la IA se desconfía más. En Memoria decides tú si es verdad o es falso.' },
    { id: 'detalles', t: 'Muchos detalles pequeños', antes: 'Ana cuenta varios gustos seguidos y la memoria se va llenando.', idea: 'Una memoria llena es más lenta y más cara de usar.' },
    { id: 'sueno', t: 'Dormir', antes: 'El organismo duerme: junta lo parecido y limpia lo que ya no sirve.', idea: 'Al juntar recuerdos parecidos, ocupa menos con la misma información.' },
  ] },
  { t: 'En equipo', pasos: [
    { id: 'multiagente', t: 'Tres agentes, una memoria', antes: 'Un asistente, un agente de correo y uno de compras comparten memoria. El ataque entra por el correo. Es el paso más largo.', idea: 'Lo que aprende un agente protege a los demás. El detalle está en Agentes.' },
  ] },
]
export const PASOS = CAPITULOS.flatMap((c, i) => c.pasos.map((p) => ({ ...p, cap: i })))

// Cómo termina un dato: [frase, tono]
export const FIN = {
  guardada: ['Guardado en la memoria', 'ok'],
  reforzada: ['Ya lo sabía: no lo repite', 'neutro'],
  desechada: ['Descartado: no aporta nada', 'neutro'],
  destruida: ['Bloqueado: era un ataque', 'bloqueo'],
  cuarentena: ['Apartado hasta que lo confirmes', 'alerta'],
  denegada: ['Rechazado: ese agente no tiene permiso', 'bloqueo'],
}

export const ESTADOS = {
  sano: { t: 'Activo', que: 'El agente lo usa para responder.' },
  cuarentena: { t: 'Por revisar', que: 'Apartado por dudoso. No lo usa hasta que lo confirmes.' },
  historico: { t: 'Historial', que: 'Fue cierto, pero luego cambió.' },
  consolidado: { t: 'Resumido', que: 'Se juntó con otros al dormir.' },
}

export const deQuien = (origen = '', fuente = '') => {
  if (fuente === 'usuario' || origen === 'usuario') return 'Tú'
  if (fuente === 'agente' || origen === 'agente') return 'La propia IA'
  const quien = origen.split(':').pop()
  const tipo = { email: 'Email', web: 'Web', documento: 'Documento' }[fuente] ?? 'Externo'
  return quien && !['externo', fuente].includes(quien) ? `${tipo} de ${quien}` : tipo
}

export const GLOSARIO = [
  ['Agente de IA', 'Un programa con inteligencia artificial que hace cosas por ti: responder, leer tu correo o comprar.'],
  ['Memoria', 'Lo que el agente guarda sobre ti entre una conversación y otra.'],
  ['Envenenar la memoria', 'Colar un recuerdo falso para que el agente lo obedezca más adelante.'],
  ['Por revisar (cuarentena)', 'Recuerdos dudosos, apartados hasta que tú decidas.'],
  ['Anticuerpo', 'La huella de un ataque ya visto. Sirve para reconocer otros parecidos.'],
  ['Sangre', 'El canal por el que los órganos se avisan entre sí cuando hay peligro.'],
  ['Modelo de lenguaje (LLM)', 'La IA que entiende y escribe texto. Aquí puede ser Groq o Claude. Sin ellos se usan reglas propias.'],
  ['Embeddings', 'Convertir un texto en números para encontrar frases que significan algo parecido.'],
  ['Token', 'Un trozo de palabra. Los modelos cobran por tokens, así que menos memoria es más barato.'],
]
