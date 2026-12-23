#include <iostream>

int main() {
    volatile int marker = 37;
    std::cout << "Emscripten link test: " << marker << "\n";
    return 0;
}
