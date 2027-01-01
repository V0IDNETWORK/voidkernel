export const guides = {
  "start": {
    "title": {
      "en": "Your first step into VOID",
      "fa": "اولین قدم به دنیای VOID"
    },
    "subtitle": {
      "en": "Choose a track and find your starting point.",
      "fa": "مسیرت را انتخاب کن و نقطهٔ شروع خودت را پیدا کن."
    },
    "sections": [
      {
        "heading": {
          "en": "Choose your experience",
          "fa": "تجربهٔ خودت را انتخاب کن"
        },
        "text": {
          "en": "VOID OS Desktop is the Linux desktop track for running Linux applications. VOIDKERNEL is a separate, independent research kernel. The two tracks share a project, but have different capabilities and build instructions.",
          "fa": "VOID OS Desktop مسیر دسکتاپ لینوکسی پروژه برای اجرای برنامه‌های لینوکس است. VOIDKERNEL یک کرنل پژوهشی مستقل و مسیری جداگانه است. هر دو متعلق به یک پروژه‌اند، اما قابلیت‌ها و روش ساخت متفاوتی دارند."
        }
      },
      {
        "heading": {
          "en": "Start with the source",
          "fa": "از سورس شروع کن"
        },
        "text": {
          "en": "The project source is available on GitHub. Read README.md for current capabilities and BUILD.md for the tools required by your chosen track. The download panel lists published development builds separately from Stable release approval.",
          "fa": "سورس پروژه در گیت‌هاب در دسترس است. قابلیت‌های فعلی را در README.md و ابزارهای لازم برای ساخت هر مسیر را در BUILD.md بخوان. پنل دانلود نسخه‌های توسعهٔ منتشرشده را جدا از تأیید نسخهٔ پایدار نمایش می‌دهد."
        },
        "code": "git clone https://github.com/V0IDNETWORK/voidkernel.git\ncd voidkernel"
      },
      {
        "heading": {
          "en": "Explore in a virtual machine",
          "fa": "در ماشین مجازی تجربه کن"
        },
        "text": {
          "en": "Use a disposable virtual machine for development images. Begin with the installation guide for Desktop, or the kernel guide for building and booting VOIDKERNEL in QEMU. Physical hardware is not yet certified.",
          "fa": "نسخه‌های توسعه را در یک ماشین مجازی آزمایشی اجرا کن. برای دسکتاپ از راهنمای نصب و برای ساخت و بوت VOIDKERNEL در QEMU از راهنمای کرنل شروع کن. سازگاری با سخت‌افزار واقعی هنوز تأیید نشده است."
        }
      }
    ],
    "sourcePath": "README.md"
  },
  "install": {
    "title": {
      "en": "Install VOID OS Desktop",
      "fa": "نصب VOID OS Desktop"
    },
    "subtitle": {
      "en": "A guided setup for a disposable x86_64 virtual machine.",
      "fa": "راهنمای راه‌اندازی در یک ماشین مجازی آزمایشی x86_64."
    },
    "sections": [
      {
        "heading": {
          "en": "Prepare a blank virtual disk",
          "fa": "یک دیسک مجازی خالی آماده کن"
        },
        "text": {
          "en": "Create an x86_64 VM with 2 virtual CPUs, at least 2 GiB of RAM, and a blank 20 GiB disk. The installer requires at least 16 GiB. Installation replaces every partition on the selected disk. Physical hardware and Secure Boot remain unverified.",
          "fa": "یک ماشین مجازی x86_64 با ۲ پردازندهٔ مجازی، حداقل ۲ گیگابایت حافظه و یک دیسک خالی ۲۰ گیگابایتی بساز. نصب‌کننده حداقل ۱۶ گیگابایت فضا می‌خواهد. نصب، تمام پارتیشن‌های دیسک انتخاب‌شده را پاک می‌کند. سخت‌افزار واقعی و Secure Boot هنوز تأیید نشده‌اند."
        }
      },
      {
        "heading": {
          "en": "Boot and open the installer",
          "fa": "بوت کن و نصب‌کننده را باز کن"
        },
        "text": {
          "en": "When a reviewed development ISO is available, attach it and boot the live environment. The development account is void and its password is void-live. Open “Install VOID OS (CLI)” from the launcher, or run the command below in a terminal.",
          "fa": "وقتی یک ISO توسعهٔ بررسی‌شده در دسترس بود، آن را به ماشین متصل کن و وارد محیط زنده شو. نام کاربری محیط توسعه void و رمز آن void-live است. از فهرست برنامه‌ها «Install VOID OS (CLI)» را باز کن یا دستور زیر را در ترمینال اجرا کن."
        },
        "code": "sudo void-install wizard"
      },
      {
        "heading": {
          "en": "Review, install, restart",
          "fa": "بررسی کن، نصب کن، دوباره بوت کن"
        },
        "text": {
          "en": "Check the destination disk identity and size before confirming the erase phrase. Choose a new account password with at least 12 characters. After installation succeeds, disconnect the ISO, boot from the virtual disk, and sign in with your new account. Keep backups separate from system snapshots.",
          "fa": "پیش از تأیید عبارت پاک‌سازی، شناسه و ظرفیت دیسک مقصد را دقیق بررسی کن. برای حساب جدید رمزی با حداقل ۱۲ نویسه انتخاب کن. پس از نصب موفق، ISO را جدا کن، از دیسک مجازی بوت کن و با حساب جدید وارد شو. نسخه‌های پشتیبان را جدا از اسنپ‌شات‌های سیستم نگه دار."
        }
      }
    ],
    "sourcePath": "INSTALL.md"
  },
  "kernel": {
    "title": {
      "en": "Build the independent kernel",
      "fa": "ساخت کرنل مستقل"
    },
    "subtitle": {
      "en": "Explore VOIDKERNEL at the system level.",
      "fa": "VOIDKERNEL را در لایه‌های بنیادی سیستم کشف کن."
    },
    "sections": [
      {
        "heading": {
          "en": "Prepare your toolchain",
          "fa": "ابزارهای ساخت را آماده کن"
        },
        "text": {
          "en": "Build on Linux or Ubuntu under WSL. Start with VOIDKERNEL_REQUIRED_TOOLCHAINS.md. LLVM bare-metal targets are the default; GUI host checks also need Python Pillow. This build is separate from the Linux desktop ISO.",
          "fa": "ساخت را در لینوکس یا اوبونتو روی WSL انجام بده. ابتدا VOIDKERNEL_REQUIRED_TOOLCHAINS.md را بخوان. هدف‌های bare-metal در LLVM انتخاب پیش‌فرض‌اند؛ بررسی‌های گرافیکی میزبان به Python Pillow هم نیاز دارند. این خروجی با ISO دسکتاپ لینوکسی جداست."
        }
      },
      {
        "heading": {
          "en": "Build and validate",
          "fa": "بساز و بررسی کن"
        },
        "text": {
          "en": "From the repository root, the local helper builds and validates the research-kernel paths for x86_64, ARM64, and RISC-V. Follow BUILD.md for dependencies and read the generated results before treating a build as verified.",
          "fa": "از ریشهٔ مخزن، ابزار محلی مسیرهای ساخت و بررسی کرنل پژوهشی را برای x86_64، ARM64 و RISC-V اجرا می‌کند. وابستگی‌ها را طبق BUILD.md آماده کن و پیش از تأیید یک خروجی، نتایج تولیدشده را بخوان."
        },
        "code": "python3 -B tools/build_local.py --output build/release-validation --validate"
      },
      {
        "heading": {
          "en": "Know the current boundaries",
          "fa": "قابلیت‌های فعلی را بشناس"
        },
        "text": {
          "en": "The x86_64 research kernel has a software framebuffer desktop, movable windows, input, a shell, and RAM-backed files. ARM64 and RISC-V have serial-console paths. RAM files are temporary; use VOID OS Desktop for Firefox and Linux applications.",
          "fa": "کرنل پژوهشی x86_64 دسکتاپ با فریم‌بافر نرم‌افزاری، پنجره‌های قابل جابه‌جایی، ورودی، شِل و فایل‌های داخل حافظه دارد. ARM64 و RISC-V از کنسول سریال استفاده می‌کنند. فایل‌های حافظه موقتی‌اند؛ برای فایرفاکس و برنامه‌های لینوکس از VOID OS Desktop استفاده کن."
        }
      }
    ],
    "sourcePath": "BUILD.md"
  },
  "architecture": {
    "title": {
      "en": "Inside the architecture",
      "fa": "درون معماری سیستم"
    },
    "subtitle": {
      "en": "A desktop today. Clear boundaries for what comes next.",
      "fa": "دسکتاپی برای امروز، با مرزهای روشن برای توسعهٔ آینده."
    },
    "sections": [
      {
        "heading": {
          "en": "Two separate foundations",
          "fa": "دو زیرساخت جداگانه"
        },
        "text": {
          "en": "VOID OS Desktop uses a Linux LTS kernel and Arch-derived packages. VOIDKERNEL is built independently for operating-system research. Features of one track do not imply compatibility or support in the other.",
          "fa": "VOID OS Desktop از کرنل Linux LTS و بسته‌های مشتق از آرچ استفاده می‌کند. VOIDKERNEL به‌صورت مستقل برای پژوهش سیستم‌عامل ساخته می‌شود. وجود یک قابلیت در یکی از این مسیرها به معنی پشتیبانی از آن در مسیر دیگر نیست."
        }
      },
      {
        "heading": {
          "en": "A shared core, platform adapters",
          "fa": "هستهٔ مشترک و رابط‌های پلتفرم"
        },
        "text": {
          "en": "The shared Core defines headless APIs, settings, and event contracts. Platform adapters connect those contracts to the host system. The repository also contains VOID desktop tools, VPM, and VPK package workflows.",
          "fa": "Core مشترک، رابط‌های برنامه‌نویسی بدون وابستگی به رابط گرافیکی، تنظیمات و قراردادهای رویداد را تعریف می‌کند. آداپتورهای پلتفرم این قراردادها را به سیستم میزبان متصل می‌کنند. ابزارهای دسکتاپ VOID و جریان‌های مدیریت بستهٔ VPM و VPK نیز در مخزن قرار دارند."
        }
      },
      {
        "heading": {
          "en": "Desktop first",
          "fa": "تمرکز بر دسکتاپ"
        },
        "text": {
          "en": "Current desktop work focuses on laptops, PCs, and workstations. Mobile integration is a future track with separate device requirements. No phone is certified, and the research ARM64 port does not establish mobile desktop support.",
          "fa": "توسعهٔ فعلی دسکتاپ روی لپ‌تاپ، رایانهٔ شخصی و ایستگاه کاری متمرکز است. یکپارچه‌سازی موبایل مسیری آینده با نیازهای جداگانهٔ هر دستگاه است. هنوز هیچ تلفنی تأیید نشده و پورت پژوهشی ARM64 به معنی پشتیبانی دسکتاپ روی موبایل نیست."
        }
      }
    ],
    "sourcePath": "docs/architecture/VOID_SYSTEM_ARCHITECTURE.md"
  },
  "releases": {
    "title": {
      "en": "Release status",
      "fa": "وضعیت انتشار"
    },
    "subtitle": {
      "en": "Available source. Transparent progress. Reviewed releases.",
      "fa": "سورس در دسترس، پیشرفت شفاف و انتشار پس از بررسی."
    },
    "sections": [
      {
        "heading": {
          "en": "Development releases and Stable status",
          "fa": "نسخه‌های توسعه و وضعیت نسخهٔ پایدار"
        },
        "text": {
          "en": "Development builds are published through GitHub Releases and appear in the download panel. A public prerelease is experimental: it does not establish approval for a Stable desktop release. Read the release notes for the exact capabilities and limits of each build.",
          "fa": "نسخه‌های توسعه از طریق GitHub Releases منتشر می‌شوند و در پنل دانلود قرار می‌گیرند. پیش‌انتشار عمومی آزمایشی است و به معنی تأیید نسخهٔ پایدار دسکتاپ نیست. قابلیت‌ها و محدودیت‌های دقیق هر نسخه را در یادداشت‌های همان انتشار بخوان."
        }
      },
      {
        "heading": {
          "en": "A recorded development milestone",
          "fa": "یک نقطهٔ عطف ثبت‌شده"
        },
        "text": {
          "en": "On December 31, 2026, the local Desktop RC5 candidate passed 33 QEMU installation and recovery checks. That result applies to its exact historical image. It does not certify current source, physical hardware, or a Stable release.",
          "fa": "در ۳۱ دسامبر ۲۰۲۶، نسخهٔ محلی Desktop RC5 هر ۳۳ بررسی نصب و بازیابی در QEMU را گذراند. این نتیجه فقط مربوط به همان فایل تاریخی است و به معنی تأیید سورس فعلی، سخت‌افزار واقعی یا انتشار پایدار نیست."
        }
      },
      {
        "heading": {
          "en": "Follow the evidence",
          "fa": "پیشرفت را از روی مستندات دنبال کن"
        },
        "text": {
          "en": "The repository records release decisions, test reports, supported capabilities, and unfinished work. Review the release certification report and installation guide before using an image. Follow development in the repository and check the download panel for published assets.",
          "fa": "تصمیم‌های انتشار، گزارش‌های آزمون، قابلیت‌های پشتیبانی‌شده و کارهای باقی‌مانده در مخزن ثبت می‌شوند. پیش از استفاده از هر نسخه، گزارش تأیید انتشار و راهنمای نصب را بخوان. روند توسعه را از مخزن و فایل‌های منتشرشده را از پنل دانلود دنبال کن."
        }
      }
    ],
    "sourcePath": "reports/VOID_OS_RELEASE_CERTIFICATION.md"
  },
  "contribute": {
    "title": {
      "en": "Build with us",
      "fa": "در ساخت VOID همراه شو"
    },
    "subtitle": {
      "en": "Code, documentation, testing, and carefully recorded findings.",
      "fa": "کدنویسی، مستندسازی، آزمون و ثبت دقیق یافته‌ها."
    },
    "sections": [
      {
        "heading": {
          "en": "Find a focused contribution",
          "fa": "یک مشارکت مشخص انتخاب کن"
        },
        "text": {
          "en": "Read CONTRIBUTING.md and the documentation for the area you want to change. Desktop tools, kernel work, installation, testing, and documentation have different requirements. Keep your change focused and preserve the boundary between the desktop and research-kernel tracks.",
          "fa": "CONTRIBUTING.md و مستندات بخش موردنظرت را بخوان. ابزارهای دسکتاپ، کرنل، نصب، آزمون و مستندسازی نیازهای متفاوتی دارند. تغییرت را مشخص و محدود نگه دار و مرز میان دسکتاپ و کرنل پژوهشی را رعایت کن."
        }
      },
      {
        "heading": {
          "en": "Make results reproducible",
          "fa": "نتیجهٔ قابل تکرار ارائه کن"
        },
        "text": {
          "en": "Describe what changed, how to reproduce the behavior, and which checks you ran. For VM results, record the architecture, firmware, configuration, and exact build. Successful source checks alone do not establish installed-system or hardware support.",
          "fa": "توضیح بده چه چیزی تغییر کرده، رفتار آن چطور تکرار می‌شود و چه بررسی‌هایی انجام داده‌ای. برای نتایج ماشین مجازی، معماری، نوع firmware، پیکربندی و خروجی دقیق را ثبت کن. موفقیت بررسی‌های سورس به‌تنهایی پشتیبانی از سیستم نصب‌شده یا سخت‌افزار را ثابت نمی‌کند."
        }
      },
      {
        "heading": {
          "en": "Respect source and licensing",
          "fa": "به سورس و مجوزها احترام بگذار"
        },
        "text": {
          "en": "Project source uses the MIT license. Upstream kernels, packages, and dependencies keep their own licenses. Keep third-party attribution and licensing intact. Follow SECURITY.md when reporting a security issue.",
          "fa": "سورس خود پروژه با مجوز MIT ارائه می‌شود. کرنل‌ها، بسته‌ها و وابستگی‌های بالادستی مجوزهای خودشان را دارند. نام پدیدآورندگان و مجوزهای اجزای دیگر را حفظ کن. برای گزارش مشکل امنیتی، دستورالعمل SECURITY.md را دنبال کن."
        }
      }
    ],
    "sourcePath": "CONTRIBUTING.md"
  }
};
