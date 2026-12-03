import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import * as api from './api'

// user: undefined mientras se comprueba la sesión, null sin sesión, o los datos de /api/me
const AuthContext = createContext({ user: null, follows: [], ready: true })

export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined)

  const refresh = useCallback(
    () => api.getMe().then(setUser).catch(() => setUser(null)),
    [],
  )
  useEffect(() => { refresh() }, [refresh])

  const value = useMemo(() => ({
    user: user ?? null,
    ready: user !== undefined,
    follows: user?.follows ?? [],
    login: async (email, password) => setUser(await api.login(email, password)),
    register: async (email, password, accept) => setUser(await api.register(email, password, accept)),
    logout: async () => {
      await api.logout().catch(() => {})
      setUser(null)
    },
    // tras borrar la cuenta o si el servidor dice que la sesión ya no vale
    forget: () => setUser(null),
    toggleFollow: async (iso3) => {
      if (!user) return
      const following = user.follows.includes(iso3)
      await (following ? api.unfollow(iso3) : api.follow(iso3))
      setUser((u) => u && {
        ...u,
        follows: following ? u.follows.filter((c) => c !== iso3) : [...u.follows, iso3],
      })
    },
  }), [user])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
