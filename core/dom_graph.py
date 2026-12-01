class DOMGraphBuilder:

    def __init__(self, page):
        self.page = page

    def get_container_title(self, element):

        script = """
        el => {
            function findContainer(node){
                while(node){
                    const rect =
                        node.getBoundingClientRect()
                    if(
                        rect.width > 200 &&
                        rect.height > 100
                    ){
                        return node
                    }
                    node = node.parentElement
                }
                return null
            }
            const container =
                findContainer(el)
            if(!container)
                return ""
            const headings =
                container.querySelectorAll(
                    "h1,h2,h3,h4,h5,h6"
                )
            if(headings.length)
                return headings[0].innerText
            return ""
        }
        """
        return element.evaluate(script)