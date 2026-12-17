# Instrucciones para la Foto de Perfil

## Archivo Requerido
Coloca tu foto en este directorio con el nombre exacto:
```
foto.jpg
```

## Especificaciones Técnicas
- **Formato:** JPG (preferido) o PNG
- **Dimensiones:** Mínimo 400x400 px, ideal 800x800 px
- **Ratio:** 1:1 (cuadrada) — se recorta a círculo en el CV
- **Tamaño:** < 500 KB (optimiza con compresión JPEG 85%)
- **Nombre:** `foto.jpg` (minúsculas, sin espacios)

## Guía de Estilo (ATS + RRHH)
| Aspecto | Recomendación |
|---------|---------------|
| **Fondo** | Neutro, liso (gris claro, blanco, azul muy suave). Sin objetos, texto ni sombras duras. |
| **Iluminación** | Luz natural o softbox frontal. Sin sombras en la cara, sin sobreexposición. |
| **Encadre** | Hombros y cara. Deja pequeño margen arriba y a los lados. |
| **Expresión** | Profesional, accesible, contacto visual a cámara. Sonrisa ligera o neutra segura. |
| **Ropa** | Sólida, contraste con fondo. Evita estampados, logos, cuellos muy abiertos. |
| **Calidad** | Enfoque nítido en ojos. Sin píxeles visibles, sin compresión fuerte. |
| **Actualidad** | Foto de los últimos 12-18 meses. Debe parecerse a ti hoy. |

## Qué EVITAR
- ❌ Selfies, fotos de carnet antiguas, recortes de fotos grupales
- ❌ Filtros, retoque excesivo, fondo borroso "estilo retrato" artificial
- ❌ Gafas de sol, gorras, sombreros, auriculares
- ❌ Fondos con libros, plantas, oficinas, paisajes, colores vivos
- ❌ Poses informales (brazos cruzados, apoyado, de lado)

## Cómo Prepararla (Rápido)
1. Busca pared lisa con luz de ventana frontal (no contraluz).
2. Pide a alguien que te fotografíe a altura de ojos, distancia ~1.5m.
3. Recorta a cuadrado 1:1 en cualquier editor (Photos, Preview, Canva, Photoshop).
4. Exporta JPG calidad 85%, máx 500 KB.
5. Renombra a `foto.jpg` y muévela a `cv-studio/assets/`.

## Verificación
Ejecuta:
```bash
camaljobs validate
```
Debe mostrar: `Foto: Sí`

Si dice `Foto: No`, revisa nombre (`foto.jpg` exacto), ubicación (`assets/`) y permisos de lectura.

## Privacidad
- La foto **solo se incrusta en el PDF/HTML generado localmente**.
- No se sube a ningún servidor externo.
- Puedes desactivarla en cualquier momento con `--no-photo` en los comandos.