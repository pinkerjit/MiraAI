import Foundation

struct MiraMessage: Identifiable {
    let id = UUID()
    let role: String
    let content: String
}

private struct APIMessage: Encodable {
    let role: String
    let content: String
}

private struct ChatRequest: Encodable {
    let messages: [APIMessage]
    let language: String
    let web_search: Bool
    let memory: String
    let personality: String
}

private struct ChatResponse: Decodable {
    let reply: String
    let model: String?
    let provider: String?
}

enum MiraAPIError: LocalizedError {
    case invalidServerAddress
    case badResponse
    case server(String)

    var errorDescription: String? {
        switch self {
        case .invalidServerAddress:
            return "Enter the HTTPS address of your Mira server."
        case .badResponse:
            return "Mira returned an unexpected response."
        case .server(let message):
            return message
        }
    }
}

@MainActor
final class MiraAPI: ObservableObject {
    @Published private(set) var messages: [MiraMessage] = []
    @Published private(set) var isSending = false
    @Published var errorMessage: String?

    func send(_ text: String, serverAddress: String) async {
        let prompt = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !prompt.isEmpty, !isSending else { return }

        guard let baseURL = URL(string: serverAddress.trimmingCharacters(in: .whitespacesAndNewlines)),
              baseURL.scheme == "https",
              baseURL.host != nil else {
            errorMessage = MiraAPIError.invalidServerAddress.localizedDescription
            return
        }

        messages.append(MiraMessage(role: "user", content: prompt))
        isSending = true
        errorMessage = nil
        defer { isSending = false }

        let endpoint = baseURL.appendingPathComponent("api/chat")
        var request = URLRequest(url: endpoint)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 180

        let payload = ChatRequest(
            messages: messages.map { APIMessage(role: $0.role, content: $0.content) },
            language: "auto",
            web_search: false,
            memory: "",
            personality: "warm"
        )

        do {
            request.httpBody = try JSONEncoder().encode(payload)
            let (data, response) = try await URLSession.shared.data(for: request)
            guard let http = response as? HTTPURLResponse else {
                throw MiraAPIError.badResponse
            }
            guard (200..<300).contains(http.statusCode) else {
                let detail = (try? JSONSerialization.jsonObject(with: data) as? [String: Any])?["detail"] as? String
                throw MiraAPIError.server(detail ?? "Mira server error (HTTP \(http.statusCode)).")
            }
            let result = try JSONDecoder().decode(ChatResponse.self, from: data)
            messages.append(MiraMessage(role: "assistant", content: result.reply))
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func clearConversation() {
        messages.removeAll()
        errorMessage = nil
    }
}
