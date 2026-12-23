import SwiftUI

struct ContentView: View {
    @StateObject private var api = MiraAPI()
    @AppStorage("miraServerAddress") private var serverAddress = "https://mira.local"
    @State private var draft = ""

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                serverField

                ScrollViewReader { proxy in
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 14) {
                            if api.messages.isEmpty {
                                VStack(alignment: .leading, spacing: 8) {
                                    Text("Hello, I'm Mira.")
                                        .font(.largeTitle.bold())
                                    Text("Your private AI assistant. Connect to your Mira computer on your trusted Wi-Fi network to begin.")
                                        .foregroundStyle(.secondary)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .padding(.vertical, 28)
                            }

                            ForEach(api.messages) { message in
                                HStack {
                                    if message.role == "assistant" {
                                        bubble(message.content, assistant: true)
                                        Spacer(minLength: 36)
                                    } else {
                                        Spacer(minLength: 36)
                                        bubble(message.content, assistant: false)
                                    }
                                }
                                .id(message.id)
                            }

                            if api.isSending {
                                HStack(spacing: 8) {
                                    ProgressView()
                                    Text("Mira is thinking…")
                                        .font(.footnote)
                                        .foregroundStyle(.secondary)
                                }
                                .padding(.vertical, 8)
                            }
                        }
                        .padding()
                    }
                    .onChange(of: api.messages.count) {
                        guard let last = api.messages.last else { return }
                        withAnimation { proxy.scrollTo(last.id, anchor: .bottom) }
                    }
                }

                if let error = api.errorMessage {
                    Text(error)
                        .font(.footnote)
                        .foregroundStyle(.red)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.horizontal)
                        .padding(.bottom, 6)
                }

                composer
            }
            .navigationTitle("Mira AI")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("New chat") { api.clearConversation() }
                }
            }
        }
    }

    private var serverField: some View {
        HStack(spacing: 8) {
            Image(systemName: "lock.shield")
                .foregroundStyle(.green)
            TextField("Mira server HTTPS address", text: $serverAddress)
                .textInputAutocapitalization(.never)
                .keyboardType(.URL)
                .autocorrectionDisabled()
                .font(.footnote)
        }
        .padding(10)
        .background(.secondary.opacity(0.10), in: RoundedRectangle(cornerRadius: 12))
        .padding(.horizontal)
        .padding(.top, 8)
    }

    private var composer: some View {
        HStack(alignment: .bottom, spacing: 10) {
            TextField("Message Mira…", text: $draft, axis: .vertical)
                .lineLimit(1...5)
                .padding(12)
                .background(.secondary.opacity(0.10), in: RoundedRectangle(cornerRadius: 18))

            Button {
                let outgoing = draft
                draft = ""
                Task { await api.send(outgoing, serverAddress: serverAddress) }
            } label: {
                Image(systemName: "arrow.up")
                    .font(.headline.bold())
                    .foregroundStyle(.white)
                    .frame(width: 44, height: 44)
                    .background(.tint, in: Circle())
            }
            .disabled(draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || api.isSending)
            .accessibilityLabel("Send message")
        }
        .padding()
    }

    private func bubble(_ text: String, assistant: Bool) -> some View {
        Text(text)
            .textSelection(.enabled)
            .padding(13)
            .background(
                assistant ? Color.secondary.opacity(0.12) : Color.accentColor,
                in: RoundedRectangle(cornerRadius: 18)
            )
            .foregroundStyle(assistant ? Color.primary : Color.white)
    }
}
