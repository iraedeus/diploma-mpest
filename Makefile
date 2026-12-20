VKR ?= vkr
TALK ?= talk
SEMINAR ?= talk-seminar
ENGINE ?= xelatex # Only `xelatex` or `lualatex` are allowed here

.PHONY: all clean dist-clean format depext depext-deb aspell
.SUFFIXES: .pdf .tex

all: $(VKR).pdf $(TALK).pdf $(SEMINAR).pdf

TEX_SOURCES := $(wildcard src/*.tex src/*.cls src/*.sty src/*.bst src/*.bib)

$(VKR).pdf: src/$(VKR).tex $(TEX_SOURCES)
	latexmk -cd -$(ENGINE) -synctex=1 -interaction=nonstopmode -file-line-error -shell-escape -outdir=.. $<

$(TALK).pdf: src/$(TALK).tex $(TEX_SOURCES)
	latexmk -cd -$(ENGINE) -synctex=1 -interaction=nonstopmode -file-line-error -shell-escape -outdir=.. $<

$(SEMINAR).pdf: seminar/$(SEMINAR).tex $(TEX_SOURCES) $(wildcard seminar/figures/*.pdf)
	latexmk -cd -$(ENGINE) -synctex=1 -interaction=nonstopmode -file-line-error -shell-escape -outdir=.. $<

clean:
	latexmk -cd -c -outdir=.. src/$(VKR).tex src/$(TALK).tex seminar/$(SEMINAR).tex
	@$(RM) $(VKR).pdf $(TALK).pdf $(SEMINAR).pdf *.nav *.snm *.vrb *.synctex.gz _
	@$(RM) -r _minted-*

dist-clean:
	latexmk -cd -C -outdir=.. src/$(VKR).tex src/$(TALK).tex seminar/$(SEMINAR).tex

# https://stackoverflow.com/a/12959694
# Make does not offer a recursive wildcard function, so here's one:
rwildcard=$(wildcard $1$2) $(foreach d,$(wildcard $1*),$(call rwildcard,$d/,$2))

FILES_TO_FORMAT := $(call rwildcard,./,*.tex) \
		   $(call rwildcard,./,*.cls) \
		   $(call rwildcard,./,*.bib)
#$(info $(FILES_TO_FORMAT))

format:
	$(foreach file, $(FILES_TO_FORMAT), latexindent -l -s -o=$(file) -m $(file);)

aspell:
	aspell --mode=tex -l ru --home-dir=. --personal=personal_dict.txt  -c $(FILE)

depext: depext-deb

# Not a full list of external dependencies. To be extended...
depext-deb:
	sudo apt install fonts-cmu texlive-lang-cyrillic texlive-xetex texlive-bibtex-extra texlive-science texlive-plain-generic latexmk python3-pygments --yes
	# for pzdr font
	sudo apt install texlive-fonts-recommended --yes
	sudo apt install hunspell-ru --yes
