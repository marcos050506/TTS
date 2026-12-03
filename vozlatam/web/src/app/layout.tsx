import type { Metadata } from 'next';
import localFont from 'next/font/local';
import './globals.css';
import { Providers } from './providers';
import { AppBackground } from '@/components/layout/app-background';

const geistSans = localFont({
  src: './fonts/GeistVF.woff',
  variable: '--font-geist-sans',
  weight: '100 900',
  display: 'swap',
});
const geistMono = localFont({
  src: './fonts/GeistMonoVF.woff',
  variable: '--font-geist-mono',
  weight: '100 900',
  display: 'swap',
});
/* Voz de marca: serif old-style, cálida, con carácter (no plantilla).
   Auto-alojada (subconjunto latin, variable 400–700) para no depender de la red. */
const fraunces = localFont({
  src: './fonts/Fraunces-latin.woff2',
  variable: '--font-fraunces',
  weight: '400 700',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'VozLatam · Estudio de voz',
  description:
    'Sintetiza voz en español de Cuba y Latinoamérica: elige una voz, escribe tu texto y descarga el audio.',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="es"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} ${fraunces.variable}`}
    >
      <body className="font-sans">
        <Providers>
          <AppBackground />
          {children}
        </Providers>
      </body>
    </html>
  );
}
