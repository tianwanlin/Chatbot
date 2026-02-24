import './globals.css';
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <header>
          <nav>
            {/* Navigation Links */}
          </nav>
        </header>
        <main>{children}</main> 
        <footer>
        </footer>
      </body>
    </html>
  );
}
