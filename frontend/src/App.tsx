import { useEffect, useMemo, useState } from 'react'
import './App.css'

type User = {
  id: number
  username: string
  full_name: string
  role: 'ADMIN' | 'EMPLOYEE'
  is_active: boolean
  created_at?: string
  last_login_at?: string | null
}

type Service = {
  id: number
  name: string
  description: string | null
  price: number
  currency: string
  estimated_duration_minutes: number | null
  template_file: string | null
  is_active: boolean
  created_at: string
}

type ServiceField = {
  id: number
  service_id: number
  name: string
  field_type: string
  required: boolean
  placeholder: string | null
  help_text: string | null
  position: number
}

type RequestFieldValue = {
  id: number
  request_id: number
  field_id: number
  value: string | null
}

type Request = {
  id: number
  service_id: number
  employee_id: number
  price_snapshot: number
  currency_snapshot: string
  service_name: string | null
  employee_username: string | null
  status: string
  notes: string | null
  created_at: string
  updated_at: string
  client_name: string | null
  client_id: string | null
  client_languages: string | null
  client_photo: string | null
  fields: RequestFieldValue[]
}

const API = 'http://localhost:8000'

async function api(path: string, options: RequestInit = {}) {
  const response = await fetch(API + path, {
    credentials: 'include',
    ...options,
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(data.detail || 'Error del servidor')
  }

  return data
}

function App() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api('/auth/me')
      .then(setUser)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="center">Cargando...</div>
  }

  if (!user) {
    return <Login onLogin={setUser} />
  }

  const logout = () =>
    api('/auth/logout', { method: 'POST' }).finally(() => {
      setUser(null)
    })

  return user.role === 'ADMIN' ? (
    <Admin user={user} onLogout={logout} />
  ) : (
    <Employee user={user} onLogout={logout} />
  )
}

function Login({ onLogin }: { onLogin: (user: User) => void }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')

    try {
      const user = await api('/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          username,
          password,
        }),
      })

      onLogin(user)
    } catch (error) {
      setError((error as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="brand">SGH</div>

        <h1>Iniciar sesión</h1>

        <p className="muted">
          Sistema de gestión de servicios
        </p>

        <form onSubmit={submit}>
          <label>
            Nombre de usuario
            <input
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
              autoComplete="username"
            />
          </label>

          <label>
            Contraseña
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              autoComplete="current-password"
            />
          </label>

          {error && <div className="error">{error}</div>}

          <button disabled={busy}>
            {busy ? 'Iniciando sesión...' : 'Entrar'}
          </button>
        </form>
      </div>
    </div>
  )
}

function Layout({
  user,
  title,
  children,
  onLogout,
}: {
  user: User
  title: string
  children: React.ReactNode
  onLogout: () => void
}) {
  return (
    <div className="app">
      <aside>
        <div className="brand">SGH</div>

        <div className="profile">
          <b>{user.full_name}</b>

          <span>
            {user.role === 'ADMIN'
              ? 'Administrador'
              : 'Empleado'}
          </span>
        </div>

        <button
          className="logout"
          onClick={onLogout}
        >
          Cerrar sesión
        </button>
      </aside>

      <main>
        <header>
          <h1>{title}</h1>
          <span className="status-dot">Conectado</span>
        </header>

        {children}
      </main>
    </div>
  )
}

function Admin({
  user,
  onLogout,
}: {
  user: User
  onLogout: () => void
}) {
  const [tab, setTab] = useState<
    'dashboard' | 'employees' | 'services' | 'history'
  >('dashboard')

  const titles = {
    dashboard: 'Panel de control',
    employees: 'Empleados',
    services: 'Servicios',
    history: 'Historial de operaciones',
  }

  return (
    <Layout
      user={user}
      title={titles[tab]}
      onLogout={onLogout}
    >
      <nav className="tabs">
        <button
          className={tab === 'dashboard' ? 'active' : ''}
          onClick={() => setTab('dashboard')}
        >
          Inicio
        </button>

        <button
          className={tab === 'employees' ? 'active' : ''}
          onClick={() => setTab('employees')}
        >
          Empleados
        </button>

        <button
          className={tab === 'services' ? 'active' : ''}
          onClick={() => setTab('services')}
        >
          Servicios
        </button>

        <button
          className={tab === 'history' ? 'active' : ''}
          onClick={() => setTab('history')}
        >
          Historial
        </button>
      </nav>

      {tab === 'dashboard' ? (
        <AdminDashboard />
      ) : tab === 'employees' ? (
        <Employees />
      ) : tab === 'services' ? (
        <Services />
      ) : (
        <History />
      )}
    </Layout>
  )
}

function AdminDashboard() {
  const [stats, setStats] = useState({
    employees: 0,
    services: 0,
    requests: 0,
    revenue: 0,
  })

  const [open, setOpen] = useState(false)

  useEffect(() => {
    Promise.all([
      api('/employees'),
      api('/services'),
      api('/service-requests'),
    ]).then(([employees, services, requests]) => {
      setStats({
        employees: employees.filter(
          (item: User) => item.is_active
        ).length,

        services: services.filter(
          (item: Service) => item.is_active
        ).length,

        requests: requests.length,

        revenue: requests.reduce(
          (total: number, item: Request) =>
            total + Number(item.price_snapshot),
          0
        ),
      })
    })
  }, [])

  return (
    <>
      <div className="toolbar">
        <button onClick={() => setOpen(true)}>
          Cambiar contraseña de administrador
        </button>
      </div>

      <div className="grid stats">
        <Stat
          label="Empleados activos"
          value={stats.employees}
        />

        <Stat
          label="Servicios activos"
          value={stats.services}
        />

        <Stat
          label="Operaciones"
          value={stats.requests}
        />

        <Stat
          label="Ingresos"
          value={`${stats.revenue.toFixed(2)} €`}
        />
      </div>

      {open && (
        <AdminPasswordModal
          onClose={() => setOpen(false)}
        />
      )}
    </>
  )
}

function AdminPasswordModal({
  onClose,
}: {
  onClose: () => void
}) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [error, setError] = useState('')

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setError('')

    try {
      await api('/auth/change-password', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          current_password: current,
          new_password: next,
        }),
      })

      alert('Contraseña actualizada')
      onClose()
    } catch (error) {
      setError((error as Error).message)
    }
  }

  return (
    <Modal
      title="Cambiar contraseña de administrador"
      onClose={onClose}
    >
      <form onSubmit={submit}>
        <label>
          Contraseña actual
          <input
            type="password"
            value={current}
            onChange={(event) =>
              setCurrent(event.target.value)
            }
            required
          />
        </label>

        <label>
          Nueva contraseña
          <input
            type="password"
            value={next}
            onChange={(event) =>
              setNext(event.target.value)
            }
            minLength={8}
            required
          />
        </label>

        {error && <div className="error">{error}</div>}

        <button>Guardar</button>
      </form>
    </Modal>
  )
}

function Stat({
  label,
  value,
}: {
  label: string
  value: string | number
}) {
  return (
    <div className="card stat">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

function Employees() {
  const [items, setItems] = useState<User[]>([])
  const [open, setOpen] = useState(false)
  const [passwordFor, setPasswordFor] =
    useState<User | null>(null)

  const [form, setForm] = useState({
    username: '',
    full_name: '',
    password: '',
  })

  const [newPassword, setNewPassword] = useState('')
  const [error, setError] = useState('')

  const load = () => {
    api('/employees')
      .then(setItems)
      .catch((error) =>
        setError((error as Error).message)
      )
  }

  useEffect(() => {
    load()
  }, [])

  async function createEmployee(
    event: React.FormEvent
  ) {
    event.preventDefault()

    try {
      await api('/employees', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(form),
      })

      setOpen(false)

      setForm({
        username: '',
        full_name: '',
        password: '',
      })

      load()
    } catch (error) {
      setError((error as Error).message)
    }
  }

  return (
    <>
      <div className="toolbar">
        <button onClick={() => setOpen(true)}>
          + Nuevo empleado
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Nombre</th>
              <th>Usuario</th>
              <th>Estado</th>
              <th>Último acceso</th>
              <th>Acciones</th>
            </tr>
          </thead>

          <tbody>
            {items.map((employee) => (
              <tr key={employee.id}>
                <td>{employee.full_name}</td>

                <td>{employee.username}</td>

                <td>
                  <span
                    className={
                      employee.is_active
                        ? 'badge success'
                        : 'badge'
                    }
                  >
                    {employee.is_active
                      ? 'Activo'
                      : 'Bloqueado'}
                  </span>
                </td>

                <td>
                  {employee.last_login_at
                    ? new Date(
                        employee.last_login_at
                      ).toLocaleString('es-ES')
                    : '—'}
                </td>

                <td>
                  <div className="actions">
                    <button
                      className="small"
                      onClick={() =>
                        api(
                          `/employees/${employee.id}/status`,
                          { method: 'PATCH' }
                        ).then(load)
                      }
                    >
                      {employee.is_active
                        ? 'Bloquear'
                        : 'Activar'}
                    </button>

                    <button
                      className="small"
                      onClick={() => {
                        setPasswordFor(employee)
                        setNewPassword('')
                      }}
                    >
                      Cambiar contraseña
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {open && (
        <Modal
          title="Añadir empleado"
          onClose={() => setOpen(false)}
        >
          <form onSubmit={createEmployee}>
            <label>
              Nombre completo
              <input
                value={form.full_name}
                onChange={(event) =>
                  setForm({
                    ...form,
                    full_name: event.target.value,
                  })
                }
                required
              />
            </label>

            <label>
              Nombre de usuario
              <input
                value={form.username}
                onChange={(event) =>
                  setForm({
                    ...form,
                    username: event.target.value,
                  })
                }
                required
              />
            </label>

            <label>
              Contraseña temporal
              <input
                type="password"
                value={form.password}
                onChange={(event) =>
                  setForm({
                    ...form,
                    password: event.target.value,
                  })
                }
                required
                minLength={8}
              />
            </label>

            <button>Crear empleado</button>
          </form>
        </Modal>
      )}

      {passwordFor && (
        <Modal
          title={`Cambiar contraseña — ${passwordFor.full_name}`}
          onClose={() => setPasswordFor(null)}
        >
          <form
            onSubmit={async (event) => {
              event.preventDefault()

              try {
                await api(
                  `/employees/${passwordFor.id}/reset-password`,
                  {
                    method: 'POST',
                    headers: {
                      'Content-Type':
                        'application/json',
                    },
                    body: JSON.stringify({
                      new_password: newPassword,
                    }),
                  }
                )

                setPasswordFor(null)
              } catch (error) {
                setError(
                  (error as Error).message
                )
              }
            }}
          >
            <label>
              Nueva contraseña
              <input
                type="password"
                value={newPassword}
                onChange={(event) =>
                  setNewPassword(
                    event.target.value
                  )
                }
                required
                minLength={8}
              />
            </label>

            <button>Guardar contraseña</button>
          </form>
        </Modal>
      )}
    </>
  )
}

function Services() {
  const [items, setItems] = useState<Service[]>([])
  const [open, setOpen] = useState(false)
  const [selected, setSelected] =
    useState<Service | null>(null)

  const load = () => {
    api('/services').then(setItems)
  }

  useEffect(() => {
    load()
  }, [])

  if (selected) {
    return (
      <ServiceDetails
        service={selected}
        onBack={() => {
          setSelected(null)
          load()
        }}
      />
    )
  }

  return (
    <>
      <div className="toolbar">
        <button onClick={() => setOpen(true)}>
          + Nuevo servicio
        </button>
      </div>

      <div className="service-grid">
        {items.map((service) => (
          <div
            className="card service-card"
            key={service.id}
          >
            <span
              className={
                service.is_active
                  ? 'badge success'
                  : 'badge'
              }
            >
              {service.is_active
                ? 'Activo'
                : 'Bloqueado'}
            </span>

            <h3>{service.name}</h3>

            <p>
              {service.description ||
                'Sin descripción'}
            </p>

            <div className="price-line">
              <b>
                {Number(service.price).toFixed(2)}{' '}
                {service.currency}
              </b>
            </div>

            {service.template_file && (
              <span className="muted">
                Demo disponible
              </span>
            )}

            <div className="actions">
              <button
                className="small"
                onClick={() =>
                  setSelected(service)
                }
              >
                Configurar
              </button>

              <button
                className="small"
                onClick={() =>
                  api(
                    `/services/${service.id}/status`,
                    { method: 'PATCH' }
                  ).then(load)
                }
              >
                {service.is_active
                  ? 'Bloquear'
                  : 'Activar'}
              </button>

              <button
                className="small danger"
                onClick={async () => {
                  if (
                    confirm(
                      `¿Eliminar ${service.name}?`
                    )
                  ) {
                    await api(
                      `/services/${service.id}`,
                      { method: 'DELETE' }
                    )

                    load()
                  }
                }}
              >
                Eliminar
              </button>
            </div>
          </div>
        ))}
      </div>

      {open && (
        <CreateService
          onClose={() => setOpen(false)}
          onCreated={load}
        />
      )}
    </>
  )
}

function CreateService({
  onClose,
  onCreated,
}: {
  onClose: () => void
  onCreated: () => void
}) {
  const [form, setForm] = useState({
    name: '',
    description: '',
    price: '',
    currency: 'EUR',
    estimated_duration_minutes: '',
  })

  const [demo, setDemo] = useState<File | null>(null)
  const [error, setError] = useState('')

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setError('')

    try {
      const formData = new FormData()

      Object.entries(form).forEach(([key, value]) => {
        if (value) {
          formData.append(key, value)
        }
      })

      if (demo) {
        formData.append('template_file', demo)
      }

      await api('/services', {
        method: 'POST',
        body: formData,
      })

      onClose()
      onCreated()
    } catch (error) {
      setError((error as Error).message)
    }
  }

  return (
    <Modal title="Crear servicio" onClose={onClose}>
      <form onSubmit={submit}>
        <label>
          Nombre del servicio
          <input
            value={form.name}
            onChange={(event) =>
              setForm({
                ...form,
                name: event.target.value,
              })
            }
            required
          />
        </label>

        <label>
          Descripción
          <textarea
            value={form.description}
            onChange={(event) =>
              setForm({
                ...form,
                description: event.target.value,
              })
            }
          />
        </label>

        <div className="form-row">
          <label>
            Precio
            <input
              type="number"
              step="0.01"
              min="0"
              value={form.price}
              onChange={(event) =>
                setForm({
                  ...form,
                  price: event.target.value,
                })
              }
              required
            />
          </label>

          <label>
            Moneda
            <input
              value={form.currency}
              onChange={(event) =>
                setForm({
                  ...form,
                  currency: event.target.value,
                })
              }
            />
          </label>
        </div>

        <label>
          Demo del servicio (.docx)
          <input
            type="file"
            accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(event) =>
              setDemo(
                event.target.files?.[0] || null
              )
            }
          />

          <small>
            El empleado podrá abrir este ejemplo
            antes de realizar el servicio.
          </small>
        </label>

        {error && (
          <div className="error">{error}</div>
        )}

        <button>Crear servicio</button>
      </form>
    </Modal>
  )
}

function ServiceDetails({
  service,
  onBack,
}: {
  service: Service
  onBack: () => void
}) {
  const [fields, setFields] =
    useState<ServiceField[]>([])

  const [error, setError] = useState('')

  const [newField, setNewField] = useState({
    name: '',
    field_type: 'text',
    required: true,
    placeholder: '',
    help_text: '',
  })

  const load = () => {
    api(`/services/${service.id}/fields`)
      .then(setFields)
      .catch((error) =>
        setError((error as Error).message)
      )
  }

  useEffect(() => {
    load()
  }, [service.id])

  async function addField(
    event: React.FormEvent
  ) {
    event.preventDefault()
    setError('')

    try {
      await api(
        `/services/${service.id}/fields`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            ...newField,
            position: fields.length,
          }),
        }
      )

      setNewField({
        name: '',
        field_type: 'text',
        required: true,
        placeholder: '',
        help_text: '',
      })

      load()
    } catch (error) {
      setError((error as Error).message)
    }
  }

  async function removeField(id: number) {
    if (!confirm('¿Eliminar este requisito?')) {
      return
    }

    try {
      await api(`/services/fields/${id}`, {
        method: 'DELETE',
      })

      load()
    } catch (error) {
      setError((error as Error).message)
    }
  }

  return (
    <div>
      <button
        className="back"
        onClick={onBack}
      >
        ← Servicios
      </button>

      <div className="card form-card">
        <span
          className={
            service.is_active
              ? 'badge success'
              : 'badge'
          }
        >
          {service.is_active
            ? 'Activo'
            : 'Bloqueado'}
        </span>

        <h2>{service.name}</h2>

        <p>
          {service.description ||
            'Sin descripción'}
        </p>

        <div className="price-line">
          Precio del servicio:{' '}
          <b>
            {Number(service.price).toFixed(2)}{' '}
            {service.currency}
          </b>
        </div>

        {service.estimated_duration_minutes && (
          <p className="muted">
            Duración estimada:{' '}
            {service.estimated_duration_minutes}{' '}
            minutos
          </p>
        )}

        {service.template_file ? (
          <a
            className="button-link"
            href={`${API}/services/${service.id}/demo`}
            target="_blank"
            rel="noreferrer"
          >
            Abrir / descargar demo
          </a>
        ) : (
          <p className="muted">
            No hay demo cargada.
          </p>
        )}

        <h3 className="section-title">
          Información que debe solicitar el empleado
        </h3>

        <p className="muted">
          Estos requisitos son instrucciones.
          El empleado los consulta y obtiene la
          información del cliente fuera del
          sistema. No introduce datos del cliente
          aquí.
        </p>

        {fields.length === 0 ? (
          <p className="muted">
            Todavía no hay información requerida.
          </p>
        ) : (
          <div className="field-list">
            {fields.map((field) => (
              <div
                className="field-item"
                key={field.id}
              >
                <div>
                  <b>{field.name}</b>

                  <span>
                    {field.field_type}
                    {field.required
                      ? ' · Obligatorio'
                      : ' · Opcional'}
                  </span>

                  {field.help_text && (
                    <small>
                      {field.help_text}
                    </small>
                  )}
                </div>

                <button
                  className="small danger"
                  onClick={() =>
                    removeField(field.id)
                  }
                >
                  Eliminar
                </button>
              </div>
            ))}
          </div>
        )}

        <form
          className="add-field-form"
          onSubmit={addField}
        >
          <h4>
            Añadir información requerida
          </h4>

          <label>
            Nombre
            <input
              value={newField.name}
              onChange={(event) =>
                setNewField({
                  ...newField,
                  name: event.target.value,
                })
              }
              placeholder="Ej. Nombre completo"
              required
            />
          </label>

          <div className="form-row">
            <label>
              Tipo

              <select
                value={newField.field_type}
                onChange={(event) =>
                  setNewField({
                    ...newField,
                    field_type:
                      event.target.value,
                  })
                }
              >
                <option value="text">
                  Texto
                </option>

                <option value="textarea">
                  Texto largo
                </option>

                <option value="email">
                  Email
                </option>

                <option value="phone">
                  Teléfono
                </option>

                <option value="number">
                  Número
                </option>

                <option value="date">
                  Fecha
                </option>

                <option value="file">
                  Archivo
                </option>

                <option value="image">
                  Imagen
                </option>
              </select>
            </label>

            <label className="check">
              <input
                type="checkbox"
                checked={newField.required}
                onChange={(event) =>
                  setNewField({
                    ...newField,
                    required:
                      event.target.checked,
                  })
                }
              />

              Obligatorio
            </label>
          </div>

          <label>
            Ayuda / instrucciones

            <textarea
              value={newField.help_text}
              onChange={(event) =>
                setNewField({
                  ...newField,
                  help_text: event.target.value,
                })
              }
              placeholder="Ej. Pedir una foto profesional al cliente"
            />
          </label>

          {error && (
            <div className="error">{error}</div>
          )}

          <button>
            Añadir requisito
          </button>
        </form>
      </div>
    </div>
  )
}

function Employee({
  user,
  onLogout,
}: {
  user: User
  onLogout: () => void
}) {
  const [services, setServices] =
    useState<Service[]>([])

  const [selected, setSelected] =
    useState<Service | null>(null)

  const [history, setHistory] =
    useState<Request[]>([])

  const [error, setError] = useState('')

  const load = () => {
    Promise.all([
      api('/services'),
      api('/service-requests/my'),
    ])
      .then(([servicesData, historyData]) => {
        setServices(servicesData)
        setHistory(historyData)
      })
      .catch((error) =>
        setError((error as Error).message)
      )
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <Layout
      user={user}
      title={
        selected
          ? 'Realizar servicio'
          : 'Servicios'
      }
      onLogout={onLogout}
    >
      {selected ? (
        <EmployeeForm
          service={selected}
          onBack={() => {
            setSelected(null)
            load()
          }}
        />
      ) : (
        <>
          {error && (
            <div className="error">{error}</div>
          )}

          <div className="service-grid">
            {services.map((service) => (
              <div
                className="card service-card"
                key={service.id}
              >
                <span className="badge success">
                  Activo
                </span>

                <h3>{service.name}</h3>

                <p>
                  {service.description ||
                    'Sin descripción'}
                </p>

                <div className="price-line">
                  <b>
                    {Number(
                      service.price
                    ).toFixed(2)}{' '}
                    {service.currency}
                  </b>
                </div>

                <div className="actions">
                  {service.template_file && (
                    <a
                      className="button-link small-link"
                      href={`${API}/services/${service.id}/demo`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Ver demo
                    </a>
                  )}

                  <button
                    onClick={() =>
                      setSelected(service)
                    }
                  >
                    Ver información y realizar
                  </button>
                </div>
              </div>
            ))}
          </div>

          <h2 className="section-title">
            Mis últimas operaciones
          </h2>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Servicio</th>
                  <th>Precio</th>
                  <th>Estado</th>
                  <th>Fecha</th>
                  <th></th>
                </tr>
              </thead>

              <tbody>
                {history.map((request) => (
                  <tr key={request.id}>
                    <td>
                      {request.service_name}
                    </td>

                    <td>
                      {Number(
                        request.price_snapshot
                      ).toFixed(2)}{' '}
                      {request.currency_snapshot}
                    </td>

                    <td>
                      {request.status ===
                      'COMPLETED'
                        ? 'Completado'
                        : request.status}
                    </td>

                    <td>
                      {new Date(
                        request.created_at
                      ).toLocaleString('es-ES')}
                    </td>

                    <td>
                      {Date.now() -
                        new Date(
                          request.created_at
                        ).getTime() <=
                        5 * 60 * 1000 && (
                        <button
                          className="small"
                          onClick={async () => {
                            if (
                              confirm(
                                '¿Deshacer esta operación?'
                              )
                            ) {
                              await api(
                                `/service-requests/${request.id}`,
                                {
                                  method: 'DELETE',
                                }
                              )

                              load()
                            }
                          }}
                        >
                          Deshacer
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Layout>
  )
}

function EmployeeForm({
  service,
  onBack,
}: {
  service: Service
  onBack: () => void
}) {
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function complete() {
    setError('')
    setSaving(true)

    try {
      const formData = new FormData()

      formData.append(
        'service_id',
        String(service.id)
      )

      await api('/service-requests', {
        method: 'POST',
        body: formData,
      })

      alert('Servicio registrado correctamente')

      onBack()
    } catch (error) {
      setError((error as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      <button
        className="back"
        onClick={onBack}
      >
        ← Servicios
      </button>

      <div className="card form-card service-work-card">
        <div className="service-work-header">
          <div>
            <span className="badge success">
              Activo
            </span>

            <h2>{service.name}</h2>
          </div>

          <div className="work-price">
            {Number(service.price).toFixed(2)}{' '}
            {service.currency}
          </div>
        </div>

        <section className="work-description-section">
          <h3>Descripción del servicio</h3>

          <div className="service-description-large">
            {service.description ||
              'No hay una descripción disponible para este servicio.'}
          </div>
        </section>

        {service.estimated_duration_minutes && (
          <p className="muted">
            Duración estimada:{' '}
            {service.estimated_duration_minutes}{' '}
            minutos
          </p>
        )}

        {service.template_file && (
          <a
            className="button-link"
            href={`${API}/services/${service.id}/demo`}
            target="_blank"
            rel="noreferrer"
          >
            Abrir demo
          </a>
        )}

        <div className="complete-box">
          <h3>Finalizar servicio</h3>

          <p className="muted">
            Cuando hayas terminado el trabajo
            solicitado por el cliente, confirma
            aquí. SGH registrará automáticamente el
            servicio, el empleado y su precio.
          </p>

          <button
            onClick={complete}
            disabled={saving}
          >
            {saving
              ? 'Registrando...'
              : '✓ Marcar servicio como realizado'}
          </button>
        </div>

        {error && (
          <div className="error">{error}</div>
        )}
      </div>
    </div>
  )
}

function History() {
  const [items, setItems] = useState<Request[]>([])
  const [error, setError] = useState('')

  const load = () => {
    api('/service-requests')
      .then(setItems)
      .catch((error) =>
        setError((error as Error).message)
      )
  }

  useEffect(() => {
    load()
  }, [])

  const stats = useMemo(
    () => ({
      total: items.length,

      completed: items.filter(
        (item) => item.status === 'COMPLETED'
      ).length,

      revenue: items.reduce(
        (total, item) =>
          total + Number(item.price_snapshot),
        0
      ),
    }),
    [items]
  )

  return (
    <>
      <div className="grid">
        <Stat
          label="Total servicios"
          value={stats.total}
        />

        <Stat
          label="Completados"
          value={stats.completed}
        />

        <Stat
          label="Ingresos"
          value={`${stats.revenue.toFixed(2)} €`}
        />
      </div>

      <div className="toolbar history-toolbar">
        <button
          onClick={() =>
            window.open(
              `${API}/service-requests/export`,
              '_blank'
            )
          }
        >
          Descargar Excel
        </button>
      </div>

      {error && (
        <div className="error">{error}</div>
      )}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Servicio</th>
              <th>Empleado</th>
              <th>Precio</th>
              <th>Estado</th>
              <th>Fecha</th>
            </tr>
          </thead>

          <tbody>
            {items.map((request) => (
              <tr key={request.id}>
                <td>{request.id}</td>

                <td>
                  {request.service_name}
                </td>

                <td>
                  {request.employee_username}
                </td>

                <td>
                  {Number(
                    request.price_snapshot
                  ).toFixed(2)}{' '}
                  {request.currency_snapshot}
                </td>

                <td>
                  {request.status ===
                  'COMPLETED'
                    ? 'Completado'
                    : request.status}
                </td>

                <td>
                  {new Date(
                    request.created_at
                  ).toLocaleString('es-ES')}
                </td>
              </tr>
            ))}

            {items.length === 0 && (
              <tr>
                <td
                  colSpan={6}
                  className="muted"
                >
                  No hay operaciones registradas.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  )
}

function Modal({
  title,
  onClose,
  children,
}: {
  title: string
  onClose: () => void
  children: React.ReactNode
}) {
  return (
    <div className="modal-backdrop">
      <div className="modal">
        <div className="modal-head">
          <h2>{title}</h2>

          <button
            className="icon"
            onClick={onClose}
            type="button"
          >
            ×
          </button>
        </div>

        {children}
      </div>
    </div>
  )
}

export default App