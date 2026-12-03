import { useLang } from '../i18n'

const CONTACT = 'ajulianrague@gmail.com'
const REPO = 'https://github.com/Ramizzz8/geofora'
const Mail = () => <a href={`mailto:${CONTACT}`}>{CONTACT}</a>
const Out = ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>

function Spanish() {
  return (
    <>
      <h2>Aviso legal</h2>
      <p>
        En cumplimiento de la Ley 34/2002, de servicios de la sociedad de la información (LSSI-CE), se informa
        de que <b>geofora.andresrami.com</b> es un proyecto personal y académico (Proyecto Intermodular del
        ciclo de Desarrollo de Aplicaciones Web), sin ánimo de lucro ni actividad comercial.
      </p>
      <ul>
        <li>Titular: Andrés Ramírez</li>
        <li>Contacto: <Mail /></li>
        <li>Código fuente: <Out href={REPO}>github.com/Ramizzz8/geofora</Out></li>
      </ul>
      <h3>Contenidos de terceros</h3>
      <p>
        GEOFORA reúne información pública de otras fuentes y siempre indica cuál es. De las noticias solo muestra
        el titular, la imagen de previsualización y un enlace al artículo original, que pertenecen a cada medio.
        Las fotos de los países proceden de Wikimedia Commons y se muestran con su autor y licencia; los textos
        de cultura, de Wikipedia (CC BY-SA); la textura de la Tierra es de la NASA (dominio público). Otras
        fuentes: GDELT, REST Countries, Natural Earth, MusicBrainz, Apple Music, Deezer, Banco Mundial, FMI y Wikidata.
      </p>
      <h3>Responsabilidad</h3>
      <p>
        La información se recopila y se traduce de forma automática, por lo que puede contener errores o no estar
        actualizada. Si eres titular de algún contenido y quieres que se retire, escribe a la dirección de contacto.
      </p>

      <h2>Política de privacidad</h2>
      <p>GEOFORA no tiene publicidad y se puede usar entera <b>sin cuenta</b>. Crear una es opcional y sirve para
        seguir países. Sin cuenta, lo único que guarda en tu navegador es el idioma que eliges, y no sale de él. Para
        saber cuántas visitas recibe usa una estadística anónima, instalada en su propio servidor.</p>
      <h3>Si creas una cuenta</h3>
      <ul>
        <li>
          <b>Responsable:</b> Andrés Ramírez (<Mail />). <b>Finalidad:</b> darte acceso a tu cuenta y mostrarte los
          países que sigues. <b>Base legal:</b> tu consentimiento al registrarte y la prestación del servicio que
          pides (art. 6.1.a y 6.1.b del RGPD).
        </li>
        <li>
          <b>Datos que se guardan:</b> tu correo, una huella de tu contraseña (la contraseña en sí no se guarda), tu
          rol, la fecha de alta, la de tu último acceso y la de tu última visita a «Mis países», y los países que
          sigues. No se pide tu nombre ni ningún otro dato. No se ceden a nadie ni se usan para enviarte publicidad.
        </li>
        <li>
          <b>Cookie de sesión:</b> al entrar se guarda la cookie <code>geofora_session</code>, que solo sirve para
          mantener tu sesión abierta. Es técnica y necesaria, no sigue lo que haces en otras webs y caduca a los 30
          días o al salir. Por eso no hace falta pedir permiso para usarla.
        </li>
        <li>
          <b>Cuánto tiempo:</b> mientras tengas la cuenta. Al borrarla se elimina todo al momento.
        </li>
        <li>
          Los intentos fallidos de entrar se cuentan unos minutos en la memoria del servidor, con tu correo y tu IP,
          para frenar a quien intente adivinar contraseñas. No se guardan en disco.
        </li>
      </ul>
      <h3>Qué datos se tratan</h3>
      <ul>
        <li>
          El servidor está alojado en Hetzner (Alemania, Unión Europea). Como en cualquier web, tu navegador envía
          tu dirección IP al conectarse, pero GEOFORA no la guarda: los registros técnicos de la aplicación no
          contienen la IP de quien visita y se sobrescriben por tamaño.
        </li>
        <li>
          Las estadísticas de visitas se hacen con <Out href="https://www.goatcounter.com">GoatCounter</Out>, instalado
          en ese mismo servidor, y los datos no se comparten con nadie. Se mide la página que visitas, la web desde la
          que llegas, el nombre y la versión de tu navegador y sistema, el tamaño de tu pantalla y tu país. Se guardan
          como totales por página y día, sin ningún identificador tuyo y sin un plazo de borrado automático. Tu IP se
          recorta antes de llegar al contador, que usa esa versión recortada solo para deducir el país y para no contar
          dos veces la misma visita durante un máximo de 8 horas.
        </li>
        <li>
          Al mostrar ciertos contenidos, tu navegador los descarga directamente de otros servicios, que reciben tu
          IP según sus propias políticas: las banderas, de <b>flagcdn.com</b>; las fotos de los países, de
          <b> Wikimedia</b>; las imágenes de las noticias, de la web de cada medio; las portadas de música, de <b>Apple</b> y
          <b> Deezer</b>; y los fragmentos de música, de <b>Deezer</b>, solo cuando pulsas reproducir.
        </li>
        <li>
          Para traducir titulares, el servidor envía el texto del titular a DeepL. No se envía ningún dato tuyo.
        </li>
      </ul>
      <h3>Tus derechos</h3>
      <p>
        Si no tienes cuenta, GEOFORA no conserva datos personales tuyos. Si la tienes, en «Mi cuenta» puedes
        descargar todos tus datos en un archivo (acceso y portabilidad), cambiar tu contraseña y borrar la cuenta
        con todo lo que contiene (supresión). Para corregir tu correo u oponerte a algún tratamiento, o para
        cualquier duda, escribe a <Mail />. Si consideras que no se respetan tus derechos, puedes reclamar ante la{' '}
        <Out href="https://www.aepd.es">Agencia Española de Protección de Datos</Out>.
      </p>
      <p className="source">Última actualización: 3 de diciembre de 2026</p>
    </>
  )
}

function English() {
  return (
    <>
      <h2>Legal notice</h2>
      <p>
        In accordance with Spanish Law 34/2002 on information society services (LSSI-CE),
        <b> geofora.andresrami.com</b> is a personal and academic project (final project of a Web Application
        Development vocational degree), non-profit and with no commercial activity.
      </p>
      <ul>
        <li>Owner: Andrés Ramírez</li>
        <li>Contact: <Mail /></li>
        <li>Source code: <Out href={REPO}>github.com/Ramizzz8/geofora</Out></li>
      </ul>
      <h3>Third-party content</h3>
      <p>
        GEOFORA brings together public information from other sources and always says which one. For news it only
        shows the headline, the preview image and a link to the original article, all of which belong to each outlet.
        Country photos come from Wikimedia Commons and are shown with their author and license; culture texts, from
        Wikipedia (CC BY-SA); the Earth texture is by NASA (public domain). Other sources: GDELT, REST Countries,
        Natural Earth, MusicBrainz, Apple Music, Deezer, the World Bank, the IMF and Wikidata.
      </p>
      <h3>Liability</h3>
      <p>
        Information is collected and translated automatically, so it may contain errors or be out of date. If you own
        any content and want it removed, please write to the contact address.
      </p>

      <h2>Privacy policy</h2>
      <p>GEOFORA has no advertising and can be used in full <b>without an account</b>. Creating one is optional and
        lets you follow countries. Without an account, the only thing it stores in your browser is the language you
        choose, and it never leaves your browser. To know how many visits it receives, it uses anonymous statistics
        installed on its own server.</p>
      <h3>If you create an account</h3>
      <ul>
        <li>
          <b>Controller:</b> Andrés Ramírez (<Mail />). <b>Purpose:</b> giving you access to your account and showing
          you the countries you follow. <b>Legal basis:</b> your consent when signing up and providing the service you
          request (GDPR art. 6.1.a and 6.1.b).
        </li>
        <li>
          <b>Data stored:</b> your email, a hash of your password (the password itself is not stored), your role, the
          date you signed up, your last sign-in and your last visit to «My countries», and the countries you follow.
          Your name and any other data are not requested. Nothing is shared with anyone or used to send you advertising.
        </li>
        <li>
          <b>Session cookie:</b> when you sign in, the <code>geofora_session</code> cookie is stored, used only to keep
          you signed in. It is technical and necessary, does not track what you do on other websites and expires after
          30 days or when you sign out. That is why no consent is needed to use it.
        </li>
        <li>
          <b>How long:</b> for as long as you keep the account. Deleting it removes everything immediately.
        </li>
        <li>
          Failed sign-in attempts are counted for a few minutes in the server&apos;s memory, with your email and IP
          address, to stop anyone trying to guess passwords. They are not written to disk.
        </li>
      </ul>
      <h3>What data is processed</h3>
      <ul>
        <li>
          The server is hosted by Hetzner (Germany, European Union). As with any website, your browser sends your IP
          address when connecting, but GEOFORA does not store it: the application&apos;s technical logs do not contain
          visitors&apos; IP addresses and are overwritten by size.
        </li>
        <li>
          Visit statistics are handled by <Out href="https://www.goatcounter.com">GoatCounter</Out>, installed on that
          same server, and the data is not shared with anyone. It measures the page you visit, the website you came
          from, the name and version of your browser and operating system, your screen size and your country. These are
          stored as totals per page and day, with no identifier of yours and no automatic deletion period. Your IP
          address is shortened before it reaches the counter, which uses the shortened version only to work out your
          country and to avoid counting the same visit twice for up to 8 hours.
        </li>
        <li>
          To show some content, your browser downloads it directly from other services, which receive your IP under
          their own policies: flags, from <b>flagcdn.com</b>; country photos, from <b>Wikimedia</b>; news images, from
          each outlet&apos;s website; music covers, from <b>Apple</b> and <b>Deezer</b>; and music previews, from
          <b> Deezer</b>, only when you press play.
        </li>
        <li>
          To translate headlines, the server sends the headline text to DeepL. None of your data is sent.
        </li>
      </ul>
      <h3>Your rights</h3>
      <p>
        Without an account, GEOFORA keeps no personal data about you. With one, in «My account» you can download all
        your data in a file (access and portability), change your password and delete the account with everything in
        it (erasure). To correct your email, object to any processing, or for any questions, write to <Mail />. If you believe your rights are not being respected, you can complain to the{' '}
        <Out href="https://www.aepd.es">Spanish Data Protection Agency</Out>.
      </p>
      <p className="source">Last updated: 3 December 2026</p>
    </>
  )
}

export default function LegalPage({ onClose }) {
  const { lang, t } = useLang()
  return (
    <aside className="panel legal" aria-label={t('legalLink')}>
      <button type="button" className="close" onClick={onClose} aria-label={t('close')}>×</button>
      <div className="panel-scroll">
        {lang === 'en' ? <English /> : <Spanish />}
      </div>
    </aside>
  )
}
