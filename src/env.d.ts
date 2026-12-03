interface ImportMetaEnv {
  /** Base URL of the heart-counter Worker, e.g. https://gazette-hearts.<you>.workers.dev */
  readonly PUBLIC_HEARTS_API?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
