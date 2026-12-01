# Doc Intelligence frontend

Vue 3, TypeScript, Vite, Pinia, Vue Router, Tailwind CSS, shadcn-vue.

Requires Node 22 (`nvm use`). Copy `.env.example` to `.env`, then:

```bash
npm install
npm run dev
```

The API client in `src/lib/api.ts` unwraps the backend envelope. Domain API modules are not included yet.
