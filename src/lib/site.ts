export const SITE = {
  title: 'The Roaring Gazette',
  subtitle: "Julius West Middle School's student newspaper",
  description:
    'The Roaring Gazette is the student-run newspaper of Julius West Middle School in Rockville, Maryland.',
  email: 'jwmsnewspaper@gmail.com',
  social: [
    { name: 'Instagram', href: 'https://instagram.com/jwms_newspaper', handle: '@jwms_newspaper' },
    { name: 'X (Twitter)', href: 'https://twitter.com/jwms_newspaper', handle: '@jwms_newspaper' },
  ],
  nav: [
    { label: 'Home', href: '/' },
    { label: 'Read the Articles', href: '/articles/' },
    { label: 'About', href: '/about/' },
  ],
} as const;
