// Persistent line-oriented HintlessPIR adapter. Input/output are hex protobufs.
// The fixed-record database is validated and preprocessed exactly once.
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

#include "pir_config.h"
#include "hintless_simplepir/server.h"

static std::string Unhex(const std::string& s) {
  std::string output;
  if (s.size() % 2 != 0) {
    throw std::runtime_error("odd-length hex input");
  }
  for (size_t i = 0; i < s.size(); i += 2) {
    output.push_back(
        static_cast<char>(std::stoi(s.substr(i, 2), nullptr, 16)));
  }
  return output;
}

static std::string Hex(const std::string& s) {
  static const char* digits = "0123456789abcdef";
  std::string output;
  output.reserve(s.size() * 2);
  for (unsigned char c : s) {
    output.push_back(digits[c >> 4]);
    output.push_back(digits[c & 15]);
  }
  return output;
}

int main(int argc, char** argv) {
  if (argc != 5) {
    std::cerr
        << "usage: pir_server_stdio BUCKETS.bin ROWS COLS RECORD_BYTES\n";
    return 2;
  }

  const std::int64_t rows = std::stoll(argv[2]);
  const std::int64_t cols = std::stoll(argv[3]);
  const int record_bytes = std::stoi(argv[4]);
  if (rows <= 0 || cols <= 0 || record_bytes <= 0) {
    std::cerr << "rows, columns, and record bytes must be positive\n";
    return 2;
  }

  const uint64_t max_value = std::numeric_limits<uint64_t>::max();
  if (static_cast<uint64_t>(rows) > max_value / static_cast<uint64_t>(cols)) {
    std::cerr << "database dimensions overflow\n";
    return 2;
  }
  const uint64_t record_count =
      static_cast<uint64_t>(rows) * static_cast<uint64_t>(cols);
  if (record_count > max_value / static_cast<std::uint64_t>(record_bytes)) {
    std::cerr << "database byte size overflows\n";
    return 2;
  }
  const uint64_t expected_bytes =
      record_count * static_cast<uint64_t>(record_bytes);

  std::error_code file_size_error;
  const std::uintmax_t actual_bytes =
      std::filesystem::file_size(argv[1], file_size_error);
  if (file_size_error ||
      actual_bytes != static_cast<std::uintmax_t>(expected_bytes)) {
    std::cerr << "database file size mismatch: expected " << expected_bytes
              << " bytes";
    if (!file_size_error) {
      std::cerr << ", found " << actual_bytes;
    }
    std::cerr << "\n";
    return 1;
  }

  auto params =
      pir_taxonomic::MakeParameters(rows, cols, record_bytes * 8);
  auto server_or = hintless_pir::hintless_simplepir::Server::Create(params);
  if (!server_or.ok()) {
    std::cerr << server_or.status() << "\n";
    return 1;
  }
  auto server = std::move(server_or.value());

  std::ifstream database(argv[1], std::ios::binary);
  if (!database) {
    std::cerr << "cannot open bucket database\n";
    return 1;
  }

  std::string record(static_cast<size_t>(record_bytes), '\0');
  for (std::uint64_t i = 0; i < record_count; ++i) {
    database.read(record.data(), record_bytes);
    if (database.gcount() != record_bytes) {
      std::cerr << "truncated database at record " << i << "\n";
      return 1;
    }
    auto status = server->GetDatabase()->Append(record);
    if (!status.ok()) {
      std::cerr << status << "\n";
      return 1;
    }
  }

  auto status = server->Preprocess();
  if (!status.ok()) {
    std::cerr << status << "\n";
    return 1;
  }

  std::string public_params_bytes;
  if (!server->GetPublicParams().SerializeToString(&public_params_bytes)) {
    std::cerr << "public params serialization failed\n";
    return 1;
  }
  std::ofstream public_params(
      "pir_public_params.pb", std::ios::binary | std::ios::trunc);
  if (!public_params ||
      !public_params.write(public_params_bytes.data(),
                           static_cast<std::streamsize>(
                               public_params_bytes.size()))) {
    std::cerr << "could not write pir_public_params.pb\n";
    return 1;
  }
  public_params.close();

  std::string line;
  while (std::getline(std::cin, line)) {
    try {
      hintless_pir::HintlessPirRequest request;
      if (!request.ParseFromString(Unhex(line))) {
        std::cout << "ERR\n" << std::flush;
        continue;
      }
      auto response = server->HandleRequest(request);
      if (!response.ok()) {
        std::cerr << response.status() << "\n";
        std::cout << "ERR\n" << std::flush;
        continue;
      }
      std::string wire;
      if (!response->SerializeToString(&wire)) {
        std::cout << "ERR\n" << std::flush;
        continue;
      }
      std::cout << Hex(wire) << "\n" << std::flush;
    } catch (const std::exception& error) {
      std::cerr << "request parse/handling error: " << error.what() << "\n";
      std::cout << "ERR\n" << std::flush;
    }
  }

  return 0;
}
