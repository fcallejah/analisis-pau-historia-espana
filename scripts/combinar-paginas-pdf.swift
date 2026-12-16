import Foundation
import PDFKit

guard CommandLine.arguments.count == 4 else {
    fatalError("Uso: combinar-paginas-pdf.swift salida.pdf pagina-a.pdf pagina-b.pdf")
}

let outputURL = URL(fileURLWithPath: CommandLine.arguments[1])
let output = PDFDocument()
var sources: [PDFDocument] = []

for path in CommandLine.arguments.dropFirst(2) {
    guard let source = PDFDocument(url: URL(fileURLWithPath: path)), source.pageCount == 1,
          let page = source.page(at: 0) else {
        fatalError("Cada archivo de entrada debe contener una página PDF.")
    }
    sources.append(source)
    output.insert(page, at: output.pageCount)
}

guard output.pageCount == 2, output.write(to: outputURL) else {
    fatalError("No se pudo escribir el PDF de dos páginas.")
}
